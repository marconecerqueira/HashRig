"""Servidor FastAPI: API JSON + painel estático."""

from __future__ import annotations

import asyncio
import base64
import binascii
import ipaddress
import os
import time
import httpx
from contextlib import asynccontextmanager, suppress
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .alerts import AlertEngine, TelegramNotifier
from .sources import node
from .blocks import BlockFeed
from .collector import Collector
from .control import ControlError
from .config import Config
from .db import Database
from .leda import Leda, LedaError

STATIC_DIR = Path(__file__).parent / "static"


class AckBody(BaseModel):
    key: str | None = None      # None = todos os alertas ativos
    undo: bool = False          # True = volta a mostrar no aviso


class ControlBody(BaseModel):
    action: str
    value: str | dict | None = None   # perfil (LuxOS) ou {frequency, coreVoltage} (AxeOS)


class LedaBody(BaseModel):
    pergunta: str = Field(min_length=1, max_length=500)


class LedaVozBody(BaseModel):
    audio: str = Field(min_length=1)                 # WAV em base64, gravado pelo navegador
    mime: str = Field(default="audio/wav", max_length=64)


class EventBody(BaseModel):
    ts: float
    key: str
    event: str


# Tailscale entrega endereços na faixa CGNAT 100.64.0.0/10.
_TAILSCALE = ipaddress.ip_network("100.64.0.0/10")
# Rede interna do app_proxy no umbrelOS (habilitada apenas com HASHRIG_PROXY_ALLOW=1).
_UMBREL_PROXY = ipaddress.ip_network("10.21.0.0/16")


def acesso_permitido(host: str) -> bool:
    """Libera o próprio Mac e a rede Tailscale; nega o resto (Wi-Fi, hotspot, internet)."""
    if not host or host in {"testclient", "localhost"}:
        return True  # sem IP de rede real: socket local ou cliente de teste
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    if os.environ.get("HASHRIG_PROXY_ALLOW") == "1" and ip in _UMBREL_PROXY:
        return True
    return ip.is_loopback or ip in _TAILSCALE


def create_app(cfg: Config, start_collector: bool = True) -> FastAPI:
    db = Database(cfg.db_path)
    notifier = (TelegramNotifier(cfg.telegram_token, cfg.telegram_chat_id)
                if cfg.telegram_token else None)
    collector = Collector(cfg, db, AlertEngine(cfg.alerts, db, notifier))
    blocks = BlockFeed(cfg)
    leda = Leda(**cfg.leda) if cfg.leda else None

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        task = asyncio.create_task(collector.run()) if start_collector else None
        try:
            yield
        finally:
            if task:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task
            await blocks.aclose()
            db.close()

    app = FastAPI(title="HashRig", lifespan=lifespan, docs_url="/api/docs", redoc_url=None)
    app.state.collector = collector

    # Acesso: só o próprio Mac e a rede Tailscale. O painel escuta em 0.0.0.0 para o
    # telemóvel entrar pelo Tailscale; qualquer outro aparelho da rede Wi-Fi leva 403.
    @app.middleware("http")
    async def somente_local_e_tailscale(request: Request, call_next):
        cliente = request.client.host if request.client else ""
        if not acesso_permitido(cliente):
            return JSONResponse(
                {"detail": "Acesso restrito: use o Tailscale ou abra no próprio Mac."},
                status_code=403,
            )
        return await call_next(request)

    # O painel não manda prazo de cache: sem isto o Safari mostrava o logo/ícones antigos.
    # "no-cache" = pode guardar, mas confere com o servidor antes de usar (resposta 304 é barata).
    @app.middleware("http")
    async def revalidate_static(request: Request, call_next):
        resp = await call_next(request)
        if not request.url.path.startswith("/api/"):
            resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.get("/api/status")
    async def status() -> dict:
        return collector.snapshot()

    @app.get("/api/history")
    async def history(range: str = "24h") -> dict:
        try:
            return await collector.history(range)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e

    @app.get("/api/blocks")
    async def found_blocks(view: str = "rede") -> dict:
        try:
            return await blocks.get(view)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e

    @app.get("/api/location")
    async def location() -> dict:
        """Local fixo do cartão de tempo ([location] no config); null = usar o do aparelho."""
        return {"location": cfg.location}

    @app.get("/api/blocks/pools")
    async def block_pools() -> dict:
        return await blocks.pool_list()

    node_cache: dict = {"at": 0.0, "value": None}

    @app.get("/api/node")
    async def own_node() -> dict:
        """Dados do seu node; node = null quando não há Mempool local."""
        if cfg.node_url and time.monotonic() - node_cache["at"] > 20:
            async with httpx.AsyncClient() as client:
                node_cache["value"] = await node.fetch(client, cfg.node_url, cfg.mempool_url)
            node_cache["at"] = time.monotonic()
        return {"node": node_cache["value"]}

    @app.get("/api/mempool")
    async def mempool_info() -> dict:
        return await blocks.mempool_stats()

    # ------------------------------------------------------------------ ações do painel
    # Exigem o cabeçalho X-Minerador: um site qualquer aberto no navegador não consegue
    # mandá-lo para cá sem permissão (CORS), então não dá para fechar cards/alertas "por fora".
    def _guard(request: Request) -> None:
        if request.headers.get("x-minerador") != "1":
            raise HTTPException(status_code=403, detail="cabeçalho X-Minerador ausente")

    @app.post("/api/miners/{miner_id}/hide")
    async def hide_miner(miner_id: str, request: Request) -> dict:
        _guard(request)
        try:
            await collector.set_hidden(miner_id, True)
        except KeyError:
            raise HTTPException(status_code=404, detail="máquina não encontrada") from None
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        return {"ok": True}

    @app.post("/api/miners/{miner_id}/show")
    async def show_miner(miner_id: str, request: Request) -> dict:
        _guard(request)
        try:
            await collector.set_hidden(miner_id, False)
        except KeyError:
            raise HTTPException(status_code=404, detail="máquina não encontrada") from None
        return {"ok": True}

    # ------------------------------------------------------------------ controle remoto (Fase 4)
    @app.get("/api/miners/{miner_id}/control")
    async def control_options(miner_id: str) -> dict:
        try:
            return await collector.control_options(miner_id)
        except KeyError:
            raise HTTPException(status_code=404, detail="máquina não encontrada") from None
        except ValueError as e:        # sem controle (só pela pool)
            raise HTTPException(status_code=400, detail=str(e)) from e
        except ControlError as e:      # máquina não respondeu
            raise HTTPException(status_code=502, detail=str(e)) from e

    @app.post("/api/miners/{miner_id}/control")
    async def control_run(miner_id: str, body: ControlBody, request: Request) -> dict:
        _guard(request)
        try:
            msg = await collector.control(miner_id, body.action, body.value)
        except KeyError:
            raise HTTPException(status_code=404, detail="máquina não encontrada") from None
        except ControlError as e:
            raise HTTPException(status_code=409, detail=str(e)) from e
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e
        return {"ok": True, "message": msg}

    def _engine() -> AlertEngine:
        if collector.alerts is None:
            raise HTTPException(status_code=404, detail="alertas desativados")
        return collector.alerts

    @app.post("/api/alerts/ack")
    async def ack_alert(body: AckBody, request: Request) -> dict:
        _guard(request)
        return {"changed": await _engine().ack(body.key, not body.undo)}

    @app.post("/api/alerts/events/delete")
    async def delete_event(body: EventBody, request: Request) -> dict:
        _guard(request)
        return {"deleted": await _engine().delete_event(body.ts, body.key, body.event)}

    @app.post("/api/alerts/events/clear")
    async def clear_events(request: Request) -> dict:
        _guard(request)
        await _engine().clear_events()
        return {"ok": True}

    @app.get("/api/leda")
    async def leda_info() -> dict:
        return {"ativa": leda is not None}

    @app.post("/api/leda")
    async def leda_ask(body: LedaBody, request: Request) -> dict:
        _guard(request)
        if leda is None:
            raise HTTPException(status_code=503, detail="A Leda ainda não tem chave: preencha [leda] api_key no config.toml.")
        try:
            return await leda.responder(body.pergunta.strip(), collector.snapshot())
        except LedaError as e:
            raise HTTPException(status_code=502, detail=str(e)) from None

    @app.post("/api/leda/voz")
    async def leda_voz(body: LedaVozBody, request: Request) -> dict:
        """Recebe o áudio gravado no navegador e devolve a resposta falada em um só fluxo."""
        _guard(request)
        if leda is None:
            raise HTTPException(status_code=503, detail="A Leda ainda não tem chave: preencha [leda] api_key no config.toml.")
        try:
            audio = base64.b64decode(body.audio, validate=True)
        except (binascii.Error, ValueError):
            raise HTTPException(status_code=422, detail="O áudio chegou corrompido. Tente falar de novo.") from None
        try:
            resposta = await leda.responder_audio(audio, body.mime, collector.snapshot())
            return {"pergunta": "", **resposta}
        except LedaError as e:
            raise HTTPException(status_code=502, detail=str(e)) from None

    @app.post("/api/leda/ouvir")
    async def leda_ouvir(body: LedaVozBody, request: Request) -> dict:
        """Só transcreve o áudio (~5 s): o front mostra o que entendeu enquanto a resposta é preparada."""
        _guard(request)
        if leda is None:
            raise HTTPException(status_code=503, detail="A Leda ainda não tem chave: preencha [leda] api_key no config.toml.")
        try:
            audio = base64.b64decode(body.audio, validate=True)
        except (binascii.Error, ValueError):
            raise HTTPException(status_code=422, detail="O áudio chegou corrompido. Tente falar de novo.") from None
        try:
            pergunta = await leda.transcrever(audio, body.mime)
        except LedaError as e:
            raise HTTPException(status_code=502, detail=str(e)) from None
        if not pergunta:
            raise HTTPException(status_code=502, detail="Não entendi. Pode falar de novo, mais pertinho do microfone?")
        return {"pergunta": pergunta}

    @app.get("/api/health")
    async def health() -> dict:
        return {"ok": True}

    @app.get("/", include_in_schema=False)
    async def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    # O Safari procura esses caminhos na raiz; sem eles o app no Dock vira um monograma com letra.
    @app.get("/apple-touch-icon.png", include_in_schema=False)
    @app.get("/apple-touch-icon-precomposed.png", include_in_schema=False)
    async def apple_touch_icon() -> FileResponse:
        return FileResponse(STATIC_DIR / "apple-touch-icon.png")

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon() -> FileResponse:
        return FileResponse(STATIC_DIR / "favicon-32.png", media_type="image/png")

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app
