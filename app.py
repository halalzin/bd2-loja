"""Ponto de entrada: python app.py

Mantido na raiz para quem prefere rodar sem -m. Equivalente a:
    python -m src.main
"""

from src.main import main

if __name__ == "__main__":
    raise SystemExit(main())
