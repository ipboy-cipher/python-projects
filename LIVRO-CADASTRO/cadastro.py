import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import json
import os
from datetime import datetime
import platform
import tempfile
import subprocess


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Mantém a localização original no computador do utilizador; noutros computadores
# usa a pasta do projeto em vez de criar uma pasta artificial chamada "C:".
LEGACY_BASE_DIR = r"C:/Users/HP/Programação/Tabela"
STORAGE_BASE_DIR = LEGACY_BASE_DIR if os.path.isdir(LEGACY_BASE_DIR) else BASE_DIR
DADOS_FILE = os.path.join(STORAGE_BASE_DIR, "dados.json")
HISTORICO_FILE = os.path.join(STORAGE_BASE_DIR, "data", "historico.json")
CREDENTIALS_FILE = os.path.join(STORAGE_BASE_DIR, "data", "credentials.json")