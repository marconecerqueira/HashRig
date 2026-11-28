import pytest
import re
from bs4 import BeautifulSoup
import os

def test_miner_card_structure():
    html_path = os.path.join(os.path.dirname(__file__), '../minerador/static/index.html')
    with open(html_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Verifica se minerCard existe no arquivo
    assert "function minerCard(m, t)" in content
    assert "class=\"card-title\"" in content
    assert "sparkSvg" in content
    assert "pill(" in content

    # Verifica se as classes CSS de animação estão presentes
    assert ".mcard { transition: opacity .3s, transform .3s; }" in content
    assert ".mcard.paused { animation-play-state: paused; }" in content
    assert ".sparkSvg { animation: spark-fade 1s ease-out; }" in content
    assert ".dayStrip { animation: day-appear .5s ease-out; }" in content
    assert "html.leve .mcard, html.leve .sparkSvg, html.leve .dayStrip { animation: none; transition: none; }" in content
    assert "@media (prefers-reduced-motion: reduce)" in content

    # Verifica se refresh() passa o parâmetro t para minerCard
    assert "const t = Date.now();" in content
    assert "visible.map(m => minerCard(m, t))" in content

    # Verifica se IntersectionObserver está presente
    assert "IntersectionObserver" in content
    assert ".mcard" in content

