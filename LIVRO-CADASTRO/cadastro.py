import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import json
import os
from datetime import datetime
import platform
import tempfile
import subprocess
import shutil
import hashlib
import secrets
import zipfile
import hmac


def _password_record(password, iterations=310000):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return {"scheme": "pbkdf2_sha256", "iterations": iterations, "salt": salt.hex(), "hash": digest.hex()}


def _verify_password(password, stored):
    if isinstance(stored, dict) and stored.get("scheme") == "pbkdf2_sha256":
        try:
            digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(stored["salt"]), int(stored.get("iterations", 310000)))
            return hmac.compare_digest(digest.hex(), str(stored.get("hash", "")))
        except (ValueError, TypeError, KeyError): return False
    return isinstance(stored, str) and hmac.compare_digest(password, stored)


def _sha256_bytes(data): return hashlib.sha256(data).hexdigest()


def _recovery_digest(code): return hashlib.sha256(code.strip().upper().encode("utf-8")).hexdigest()


def _verify_recovery_code(code, expected_hash):
    return secrets.compare_digest(_recovery_digest(code), str(expected_hash or ""))


def _normalizar_cabecalho_excel(valor):
    """Normaliza variações comuns dos cabeçalhos do Excel."""
    import unicodedata
    texto = str(valor or "").replace("\ufeff", "").strip().casefold()
    texto = "".join(
        caractere for caractere in unicodedata.normalize("NFKD", texto)
        if not unicodedata.combining(caractere)
    )
    return " ".join("".join(
        caractere if caractere.isalnum() else " "
        for caractere in texto
    ).split())


def _validar_colunas_excel(colunas):
    """Valida duas colunas na ordem processo, nome, aceitando cabeçalhos equivalentes."""
    if len(colunas) != 2:
        return False
    processo_aliases = {
        "processo", "numero processo", "numero do processo",
        "numero de processo", "n processo", "no processo", "no do processo", "no de processo", "nº processo",
        "nº do processo", "nº de processo", "num processo", "n do processo", "n de processo"
    }
    nome_aliases = {"nome", "nome completo"}
    primeira = _normalizar_cabecalho_excel(colunas[0])
    segunda = _normalizar_cabecalho_excel(colunas[1])
    return primeira in processo_aliases and segunda in nome_aliases


def _verify_audit_file(path):
    if not os.path.exists(path): return True, 0
    previous = "0" * 64
    with open(path, "r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip(): continue
            record = json.loads(line)
            stored_hash = record.pop("hash", None)
            if record.get("previous_hash") != previous: return False, line_number
            calculated = _sha256_bytes(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"))
            if not hmac.compare_digest(str(stored_hash or ""), calculated): return False, line_number
            previous = stored_hash
    return True, line_number if "line_number" in locals() else 0


def _validate_backup_archive(path):
    with zipfile.ZipFile(path, "r") as archive:
        bad_member = archive.testzip()
        if bad_member: raise ValueError(f"Arquivo ZIP danificado: {bad_member}")
        names = set(archive.namelist())
        if "dados.json" not in names: raise ValueError("O backup não contém dados.json.")
        raw_data = archive.read("dados.json")
        raw_history = archive.read("historico.json") if "historico.json" in names else b"[]"
        dados = json.loads(raw_data.decode("utf-8")); historico = json.loads(raw_history.decode("utf-8"))
        if not isinstance(dados, dict) or not isinstance(dados.get("pessoas"), list): raise ValueError("Estrutura de dados inválida no backup.")
        if not isinstance(historico, list): raise ValueError("Estrutura de histórico inválida no backup.")
        if "manifest.json" in names:
            manifest = json.loads(archive.read("manifest.json").decode("utf-8")); expected = manifest.get("sha256", {})
            if expected.get("dados.json") != _sha256_bytes(raw_data): raise ValueError("Falha de integridade: checksum de dados.json não coincide.")
            if expected.get("historico.json") != _sha256_bytes(raw_history): raise ValueError("Falha de integridade: checksum de historico.json não coincide.")
            return dados, historico, True
        return dados, historico, False


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Mantém a localização original no computador do utilizador; noutros computadores
# usa a pasta do projeto em vez de criar uma pasta artificial chamada "C:".
LEGACY_BASE_DIR = r"C:/Users/HP/Programação/Tabela"
STORAGE_BASE_DIR = LEGACY_BASE_DIR if os.path.isdir(LEGACY_BASE_DIR) else BASE_DIR
DADOS_FILE = os.path.join(STORAGE_BASE_DIR, "dados.json")
HISTORICO_FILE = os.path.join(STORAGE_BASE_DIR, "data", "historico.json")
CREDENTIALS_FILE = os.path.join(STORAGE_BASE_DIR, "data", "credentials.json")
BACKUP_DIR = os.path.join(STORAGE_BASE_DIR, "data", "backups")

# Coloca aqui o caminho da imagem da empresa (ex: r"C:/minha_empresa/logo.png") ou deixa "" para não mostrar.
COMPANY_IMAGE_PATH = "C:/Users/HP/Programação/Tabela/assets/igca.png"  #  CAMINHO DA IMAGEM AQUI se desejar

# Função utilitária para garantir ficheiros iniciais
def ensure_files_exist():
    for file_path in (DADOS_FILE, HISTORICO_FILE, CREDENTIALS_FILE):
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
    if not os.path.exists(DADOS_FILE):
        with open(DADOS_FILE, 'w', encoding='utf-8') as f:
            json.dump({"pessoas": []}, f, indent=2, ensure_ascii=False)
    if not os.path.exists(HISTORICO_FILE):
        with open(HISTORICO_FILE, 'w', encoding='utf-8') as f:
            json.dump([], f, indent=2, ensure_ascii=False)
    if not os.path.exists(CREDENTIALS_FILE):
        # Padrões: usuário Admin / senha Admin123 ; senha de operações padrão "000"
        cred = {
            "login_user": "Admin",
            "login_pass": _password_record("Admin123"),
            "operation_passwords": {
                "editar": _password_record("000"), "eliminar": _password_record("000"), "novo": _password_record("000"),
                "importar": _password_record("000"), "limpar_historico": _password_record("000")
            }
        }
        with open(CREDENTIALS_FILE, 'w', encoding='utf-8') as f:
            json.dump(cred, f, indent=2, ensure_ascii=False)

ensure_files_exist()

class ConsultaApp:
    def __init__(self, root):
        self.root = root
        self.root.geometry("980x720")
        self.root.minsize(820, 600)
        self.root.configure(bg="#F3F6FA")
        self._configure_style()
        self.load_credentials()
        self.dados = self.carregar_dados()
        self.historico = self.carregar_historico()
        self.current_user = None
        self._new_recovery_code = None
        if not self.credentials.get("recovery_key_hash"):
            self._new_recovery_code = secrets.token_hex(4).upper()
            self.credentials["recovery_key_hash"] = _recovery_digest(self._new_recovery_code)
            self.credentials["recovery_code_display"] = self._new_recovery_code
            self.credentials["recovery_code_created"] = datetime.now().isoformat(timespec="seconds")
            self.save_credentials(create_backup=False)
        self.recovery_code_display = self.credentials.get("recovery_code_display")
        os.makedirs(BACKUP_DIR, exist_ok=True)
        self.setup_interface_login()
        try:
            icon_path = os.path.join(BASE_DIR, "assets", "Logo.ico")
            if not os.path.exists(icon_path):
                icon_path = os.path.join(STORAGE_BASE_DIR, "assets", "Logo.ico")
            if os.path.exists(icon_path):
                self.root.iconbitmap(icon_path)
        except Exception:
            pass
        if self._new_recovery_code:
            self.root.after(350, self._show_recovery_code_once)

    def _configure_style(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background="#F3F6FA")
        style.configure("TLabel", background="#F3F6FA", foreground="#1E293B", font=("Arial", 10))
        style.configure("Title.TLabel", background="#F3F6FA", foreground="#123B68", font=("Arial", 22, "bold"))
        style.configure("Subtitle.TLabel", background="#F3F6FA", foreground="#64748B", font=("Arial", 10))
        style.configure("TButton", font=("Arial", 10), padding=(10, 7))
        style.configure("Primary.TButton", font=("Arial", 10, "bold"), padding=(12, 8))
        style.configure("TEntry", padding=7)
        style.configure("Treeview", font=("Arial", 10), rowheight=26)
        style.configure("Treeview.Heading", font=("Arial", 10, "bold"))

    def _show_recovery_code_once(self):
        if not self._new_recovery_code:
            return
        messagebox.showwarning(
            "Código de recuperação",
            "Guarda este código num local seguro. Ele continuará visível no ecrã de login "
            "e na interface principal até confirmares que já o guardaste.\n\n"
            f"CÓDIGO: {self._new_recovery_code}\n\n"
            "Credenciais iniciais: Admin / Admin123. Altera a palavra-passe após entrares.",
            parent=self.root
        )

    def load_credentials(self):
        with open(CREDENTIALS_FILE, "r", encoding="utf-8") as f: self.credentials = json.load(f)
        changed = False
        if isinstance(self.credentials.get("login_pass"), str):
            self.credentials["login_pass"] = _password_record(self.credentials["login_pass"]); changed = True
        passwords = self.credentials.setdefault("operation_passwords", {})
        for key, value in list(passwords.items()):
            if isinstance(value, str): passwords[key] = _password_record(value); changed = True
        if changed: self.save_credentials(create_backup=False)

    def save_credentials(self, create_backup=True):
        if create_backup and os.path.exists(CREDENTIALS_FILE):
            self._create_backup(reason="antes_de_alterar_credenciais")
        os.makedirs(os.path.dirname(CREDENTIALS_FILE), exist_ok=True)
        temp_path = CREDENTIALS_FILE + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(self.credentials, f, indent=2, ensure_ascii=False)
        os.replace(temp_path, CREDENTIALS_FILE)

    def carregar_dados(self):
        if os.path.exists(DADOS_FILE):
            with open(DADOS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"pessoas": []}

    def carregar_historico(self):
        if os.path.exists(HISTORICO_FILE):
            with open(HISTORICO_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []

    def salvar_dados(self):
        if os.path.exists(DADOS_FILE):
            self._create_backup(reason="antes_de_guardar_dados")
        self.dados["pessoas"].sort(key=lambda x: x.get("nome", "").lower())
        os.makedirs(os.path.dirname(DADOS_FILE), exist_ok=True)
        temp_path = DADOS_FILE + ".tmp"
        with open(temp_path, "w", encoding="utf-8") as f:
            json.dump(self.dados, f, indent=2, ensure_ascii=False)
        os.replace(temp_path, DADOS_FILE)

    def _create_backup(self, reason="manual"):
        os.makedirs(BACKUP_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup_path = os.path.join(BACKUP_DIR, f"livro_cadastro_{timestamp}_{reason}.zip"); temp_path = backup_path + ".tmp"
        try:
            payloads = {}
            if os.path.exists(DADOS_FILE):
                with open(DADOS_FILE, "rb") as f: payloads["dados.json"] = f.read()
            if os.path.exists(HISTORICO_FILE):
                with open(HISTORICO_FILE, "rb") as f: payloads["historico.json"] = f.read()
            payloads.setdefault("dados.json", b'{"pessoas": []}'); payloads.setdefault("historico.json", b'[]')
            manifest = {"format":"livro-cadastro-backup-v1","created_at":datetime.now().isoformat(timespec="seconds"),"reason":reason,"sha256":{k:_sha256_bytes(v) for k,v in payloads.items()}}
            with zipfile.ZipFile(temp_path,"w",compression=zipfile.ZIP_DEFLATED) as archive:
                for name,data in payloads.items(): archive.writestr(name,data)
                archive.writestr("manifest.json",json.dumps(manifest,indent=2).encode("utf-8"))
            os.replace(temp_path,backup_path); _validate_backup_archive(backup_path)
            backups=sorted([os.path.join(BACKUP_DIR,n) for n in os.listdir(BACKUP_DIR) if n.lower().endswith(".zip")],key=os.path.getmtime,reverse=True)
            for old in backups[30:]:
                try: os.remove(old)
                except OSError: pass
            if hasattr(self,"registrar_auditoria"): self.registrar_auditoria("backup_created",{"file":os.path.basename(backup_path),"verified":True})
            return backup_path
        except Exception as exc:
            try:
                if os.path.exists(temp_path): os.remove(temp_path)
            except OSError: pass
            raise RuntimeError(f"Não foi possível criar/verificar a cópia de segurança: {exc}") from exc

    def criar_backup_manual(self):
        try:
            backup_path = self._create_backup(reason="manual")
            destino = filedialog.asksaveasfilename(
                parent=self.root, title="Guardar cópia de segurança", defaultextension=".zip",
                initialfile=os.path.basename(backup_path), filetypes=[("Backup ZIP", "*.zip")]
            )
            if not destino: return
            shutil.copy2(backup_path, destino)
            messagebox.showinfo("Backup concluído", f"Cópia guardada em:\n{destino}", parent=self.root)
        except Exception as exc:
            messagebox.showerror("Erro no backup", str(exc), parent=self.root)

    def restaurar_backup(self):
        path = filedialog.askopenfilename(
            parent=self.root, title="Selecionar cópia de segurança",
            filetypes=[("Backup ZIP", "*.zip")]
        )
        if not path: return
        if not messagebox.askyesno(
            "Confirmar recuperação",
            "Os dados e o histórico atuais serão substituídos. Será criada uma cópia dos dados atuais antes de restaurar. Continuar?",
            parent=self.root
        ): return
        try:
            dados_backup, historico_backup, integridade_verificada = _validate_backup_archive(path)
            if os.path.exists(DADOS_FILE): self._create_backup(reason="antes_de_restaurar")
            os.makedirs(os.path.dirname(DADOS_FILE), exist_ok=True)
            with open(DADOS_FILE, "w", encoding="utf-8") as f: json.dump(dados_backup, f, indent=2, ensure_ascii=False)
            with open(HISTORICO_FILE, "w", encoding="utf-8") as f: json.dump(historico_backup, f, indent=2, ensure_ascii=False)
            self.dados, self.historico = dados_backup, historico_backup
            if hasattr(self, "lista_sugestoes"): self.atualizar_sugestoes()
            if hasattr(self, "resultados_text"):
                self.resultados_text.config(state=tk.NORMAL)
                self.resultados_text.delete("1.0", tk.END)
                self.resultados_text.config(state=tk.DISABLED)
            self.registrar_auditoria("backup_restored", {"file": os.path.basename(path), "checksums_verified": integridade_verificada})
            msg = "Dados e histórico restaurados; checksums verificados." if integridade_verificada else "Dados e histórico restaurados. Backup antigo sem checksums; apenas a estrutura foi validada."
            messagebox.showinfo("Recuperação concluída", msg, parent=self.root)
        except Exception as exc:
            messagebox.showerror("Erro na recuperação", f"Não foi possível restaurar o backup:\n{exc}", parent=self.root)

    def registrar_auditoria(self, evento, detalhes=None, utilizador=None):
        audit_path = os.path.join(STORAGE_BASE_DIR, "data", "auditoria.jsonl"); os.makedirs(os.path.dirname(audit_path), exist_ok=True)
        previous_hash = "0" * 64
        if os.path.exists(audit_path):
            try:
                with open(audit_path, "rb") as f: lines = [line for line in f.read().splitlines() if line.strip()]
                if lines: previous_hash = str(json.loads(lines[-1].decode("utf-8")).get("hash", previous_hash))
            except Exception: previous_hash = "AUDIT_CHAIN_WARNING"
        record = {"timestamp":datetime.now().astimezone().isoformat(timespec="seconds"),"user":utilizador if utilizador is not None else getattr(self,"current_user",None),"event":str(evento),"details":detalhes or {},"previous_hash":previous_hash}
        record["hash"] = _sha256_bytes(json.dumps(record,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8"))
        with open(audit_path,"a",encoding="utf-8",newline="\n") as f: f.write(json.dumps(record,ensure_ascii=False,sort_keys=True)+"\n")

    def verificar_auditoria(self):
        audit_path = os.path.join(STORAGE_BASE_DIR, "data", "auditoria.jsonl")
        try:
            valid, line_number = _verify_audit_file(audit_path)
            if valid:
                messagebox.showinfo("Auditoria íntegra", f"A cadeia de auditoria foi verificada. Registos examinados: {line_number}.", parent=self.root)
            else:
                messagebox.showerror("Falha na auditoria", f"A cadeia de auditoria apresenta uma inconsistência na linha {line_number}. Não apagues o ficheiro; investiga uma cópia.", parent=self.root)
        except Exception as exc:
            messagebox.showerror("Erro de auditoria", f"Não foi possível verificar o ficheiro de auditoria:\n{exc}", parent=self.root)

    def salvar_historico(self):
        with open(HISTORICO_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.historico, f, indent=2, ensure_ascii=False)

    def adicionar_ao_historico(self, termo_busca, resultado):
        registro = {
            "data": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
            "termo": termo_busca,
            "resultado": resultado,
            "usuario": self.current_user
        }
        self.historico.append(registro)
        self.salvar_historico()
        self.registrar_auditoria("search", {"term": str(termo_busca)[:120], "result": str(resultado)[:160]})

    # -----------------------------
    # Login
    # -----------------------------
    def setup_interface_login(self):
        for w in self.root.winfo_children(): w.destroy()
        self.root.title("Livro de Cadastro | Acesso seguro")
        self.root.configure(bg="#F3F6FA")
        outer = tk.Frame(self.root, bg="#F3F6FA")
        outer.pack(fill=tk.BOTH, expand=True)
        card = tk.Frame(outer, bg="#FFFFFF", highlightbackground="#DCE5F0", highlightthickness=1)
        card.place(relx=0.5, rely=0.48, anchor=tk.CENTER, width=470, height=480)
        tk.Label(card, text="LIVRO DE CADASTRO", bg="#FFFFFF", fg="#123B68",
                 font=("Arial", 21, "bold")).pack(pady=(34, 4))
        tk.Label(card, text="SISTEMA DE GESTÃO DE REGISTOS", bg="#FFFFFF", fg="#64748B",
                 font=("Arial", 9, "bold")).pack(pady=(0, 25))
        form = tk.Frame(card, bg="#FFFFFF")
        form.pack(fill=tk.X, padx=42)
        tk.Label(form, text="Utilizador", bg="#FFFFFF", fg="#334155", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(0, 5))
        self.user_entry = ttk.Entry(form, width=34)
        self.user_entry.pack(fill=tk.X, ipady=3, pady=(0, 16))
        tk.Label(form, text="Palavra-passe", bg="#FFFFFF", fg="#334155", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(0, 5))
        self.senha_entry = ttk.Entry(form, show="*", width=34)
        self.senha_entry.pack(fill=tk.X, ipady=3)
        ttk.Button(card, text="Entrar no sistema", style="Primary.TButton", command=self.verificar_login).pack(fill=tk.X, padx=42, pady=(24, 10))
        ttk.Button(card, text="Esqueci-me dos dados de acesso", command=self.recuperar_acesso).pack(fill=tk.X, padx=42, pady=(0, 6))
        if self.recovery_code_display:
            recovery_box = tk.Frame(card, bg="#FFF7D6", highlightbackground="#E8C85A", highlightthickness=1)
            recovery_box.pack(fill=tk.X, padx=24, pady=(10, 0))
            tk.Label(recovery_box, text="CÓDIGO DE RECUPERAÇÃO", bg="#FFF7D6", fg="#7A5A00",
                     font=("Arial", 8, "bold")).pack(pady=(5, 0))
            tk.Label(recovery_box, text=self.recovery_code_display, bg="#FFF7D6", fg="#7A3E00",
                     font=("Consolas", 14, "bold")).pack(pady=(0, 4))
            ttk.Button(recovery_box, text="Já guardei o código", command=self.confirmar_codigo_guardado).pack(pady=(0, 5))
        else:
            tk.Label(card, text="Acesso restrito • Código de recuperação guardado", bg="#FFFFFF", fg="#64748B", font=("Arial", 8)).pack(pady=(9, 0))
        self.user_entry.bind("<Down>", lambda e: (self.senha_entry.focus_set(), "break")[1])
        self.senha_entry.bind("<Up>", lambda e: (self.user_entry.focus_set(), "break")[1])
        self.user_entry.bind("<Return>", lambda e: (self.senha_entry.focus_set(), "break")[1])
        self.senha_entry.bind("<Return>", lambda e: (self.verificar_login(), "break")[1])
        self.senha_entry.bind("<KP_Enter>", lambda e: (self.verificar_login(), "break")[1])
        self.root.bind("<Return>", lambda e: (self.verificar_login(), "break")[1])
        self.root.bind("<KP_Enter>", lambda e: (self.verificar_login(), "break")[1])
        self.user_entry.focus_set()

    def confirmar_codigo_guardado(self):
        if not self.recovery_code_display:
            return
        if not messagebox.askyesno(
            "Confirmar código guardado",
            "Confirmas que guardaste o código de recuperação num local seguro? "
            "Depois desta confirmação, ele deixa de aparecer no ecrã, mas continua válido.",
            parent=self.root
        ):
            return
        self.credentials.pop("recovery_code_display", None)
        self.save_credentials(create_backup=False)
        self.recovery_code_display = None
        self._new_recovery_code = None
        self.setup_interface_login()

    def recuperar_acesso(self):
        top = tk.Toplevel(self.root)
        top.title("Recuperação segura de acesso")
        top.geometry("460x390")
        top.resizable(False, False)
        top.transient(self.root)
        top.grab_set()
        ttk.Label(top, text="RECUPERAR ACESSO", font=("Arial", 15, "bold")).pack(pady=(20, 8))
        ttk.Label(top, text="Introduza o código de recuperação criado para esta instalação.\nSem esse código, a recuperação automática não é possível.",
                  justify=tk.CENTER).pack(padx=18, pady=(0, 14))
        ttk.Label(top, text="Código de recuperação:").pack(anchor=tk.W, padx=34)
        recovery_entry = ttk.Entry(top, width=34, show="*")
        recovery_entry.pack(fill=tk.X, padx=34, pady=(4, 12))
        ttk.Label(top, text="Novo nome de utilizador:").pack(anchor=tk.W, padx=34)
        new_user = ttk.Entry(top, width=34)
        new_user.pack(fill=tk.X, padx=34, pady=(4, 10))
        ttk.Label(top, text="Nova palavra-passe (mínimo 8 caracteres):").pack(anchor=tk.W, padx=34)
        new_pass = ttk.Entry(top, width=34, show="*")
        new_pass.pack(fill=tk.X, padx=34, pady=(4, 12))
        def reset():
            recovery = recovery_entry.get().strip().upper()
            if not _verify_recovery_code(recovery, self.credentials.get("recovery_key_hash")):
                messagebox.showerror("Código inválido", "O código de recuperação não está correto.", parent=top)
                return
            username, password = new_user.get().strip(), new_pass.get()
            if not username or len(password) < 8:
                messagebox.showwarning("Dados inválidos", "Indica um utilizador e uma palavra-passe com pelo menos 8 caracteres.", parent=top)
                return
            new_code = secrets.token_hex(4).upper()
            self.credentials["login_user"] = username
            self.credentials["login_pass"] = _password_record(password)
            self.credentials["recovery_key_hash"] = _recovery_digest(new_code)
            self.credentials["recovery_code_display"] = new_code
            self.credentials["recovery_code_created"] = datetime.now().isoformat(timespec="seconds")
            self.save_credentials()
            self.recovery_code_display = new_code
            self._new_recovery_code = new_code
            self.registrar_auditoria("account_recovered")
            messagebox.showinfo("Acesso recuperado", f"Credenciais redefinidas. O novo código ficará visível no login e na interface principal até confirmares que o guardaste:\n\n{new_code}", parent=top)
            top.destroy()
            self.setup_interface_login()
        ttk.Button(top, text="Redefinir credenciais", style="Primary.TButton", command=reset).pack(pady=(2, 14))
        recovery_entry.focus_set()

    def verificar_login(self):
        user = self.user_entry.get().strip()
        senha = self.senha_entry.get().strip()
        if user == self.credentials.get("login_user") and _verify_password(senha, self.credentials.get("login_pass")):
            self.current_user = user
            self.registrar_auditoria("login_success")
            self.root.unbind('<Return>')
            self.setup_interface_principal()
            messagebox.showinfo("Bem-vindo", f"Bem-vindo {self.current_user}")
        else:
            self.registrar_auditoria("login_failure", {"username_attempt": user[:80]}, utilizador=None)
            messagebox.showerror("Erro", "Usuário ou senha incorretos!")
            self.senha_entry.delete(0, tk.END)

    # -----------------------------
    # Interface principal
    # -----------------------------
    def setup_interface_principal(self):
        for w in self.root.winfo_children():
            w.destroy()
        self.root.title("Sistema de Consulta")
        # Menu
        self.criar_menu()

        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        # TÍTULO no centro superior (Livro de Cadastro) - cor azul
        title_label = ttk.Label(main_frame, text="Livro de Cadastro", font=('Arial', 18, 'bold'))
        title_label.pack(anchor=tk.N)
        title_label.configure(foreground="#123B68")

        # --- Colocar aqui a imagem da empresa (se forneceres um caminho)
        # Se quiseres colocar a imagem, define COMPANY_IMAGE_PATH no topo do ficheiro com o caminho da imagem
        if COMPANY_IMAGE_PATH and os.path.exists(COMPANY_IMAGE_PATH):
            try:
                from PIL import Image, ImageTk
                img = Image.open(COMPANY_IMAGE_PATH)
                img = img.resize((180, 120))
                self.company_img = ImageTk.PhotoImage(img)
                img_label = ttk.Label(main_frame, image=self.company_img)
                img_label.pack(pady=6)
            except Exception as e:
                # Se não tiver PIL ou ocorrer erro, mostra texto e o caminho onde colocar.
                ttk.Label(main_frame, text=f"[Imagem da empresa não pôde ser carregada: {COMPANY_IMAGE_PATH}]").pack()
        else:
            # Comentário visível na interface para dizer onde colocar a imagem
            ttk.Label(main_frame, text="C:/Users/HP/Programação/Tabela/assets/logo.png").pack(pady=6)

        # Barra superior com botões
        top_frame = ttk.Frame(main_frame)
        top_frame.pack(fill=tk.X, pady=6)

        # Botão + Novo Registro (à esquerda)
        btn_adicionar = ttk.Button(top_frame, text="+ Novo Registro", command=self._protected(self.adicionar_registro, 'novo'))
        btn_adicionar.pack(side=tk.LEFT, padx=(0,8))

        # Botão Importar Dados ao lado direito do "+ Novo Registro"
        btn_importar = ttk.Button(top_frame, text="Importar Dados", command=self._protected(self.importar_dados, 'importar'))
        btn_importar.pack(side=tk.LEFT)

        # Espaço
        spacer = ttk.Label(top_frame, text="")
        spacer.pack(side=tk.LEFT, expand=True)

        # Label de busca
        ttk.Label(main_frame, text="NOME ou Nº_PROCESSO:").pack(anchor=tk.W, pady=(8,0))

        # Frame da barra de pesquisa + botão pesquisar
        search_frame = ttk.Frame(main_frame)
        search_frame.pack(fill=tk.X, pady=4)

        self.busca_entry = ttk.Entry(search_frame, width=60)
        self.busca_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.busca_entry.bind('<KeyRelease>', self.atualizar_sugestoes)
        self.busca_entry.bind("<Return>", lambda e: (self.executar_pesquisa(), "break")[1])
        self.busca_entry.bind("<KP_Enter>", lambda e: (self.executar_pesquisa(), "break")[1])

        # Botão de pesquisa com ícone/emoji
        btn_search = ttk.Button(search_frame, text="🔎", width=3, command=self.executar_pesquisa)
        btn_search.pack(side=tk.LEFT, padx=6)

        # Lista de sugestões (somente nomes/processos que começam com o termo)
        self.lista_sugestoes = tk.Listbox(main_frame, height=4, exportselection=False)
        self.lista_sugestoes.pack(fill=tk.X, pady=4)
        self.lista_sugestoes.pack_forget()
        self.lista_sugestoes.bind('<<ListboxSelect>>', self.selecionar_sugestao)

        # Área de resultados
        resultados_frame = ttk.Frame(main_frame)
        resultados_frame.pack(fill=tk.BOTH, expand=True, pady=6)

        ttk.Label(resultados_frame, text="Resultados:", font=('Arial', 10, 'bold')).pack(anchor=tk.W)

        self.resultados_text = tk.Text(resultados_frame, height=12, width=80)
        scrollbar = ttk.Scrollbar(resultados_frame, orient=tk.VERTICAL, command=self.resultados_text.yview)
        self.resultados_text.configure(yscrollcommand=scrollbar.set)
        self.resultados_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.resultados_text.config(state=tk.DISABLED)

        # Botão histórico
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.pack(fill=tk.X, pady=8)
        btn_historico = ttk.Button(bottom_frame, text="Histórico", command=self.mostrar_historico)
        btn_historico.pack(side=tk.LEFT)

        # Rodapé: código de recuperação e lembrete, sem marca pessoal.
        footer = ttk.Frame(main_frame)
        footer.pack(fill=tk.X, side=tk.BOTTOM, pady=(4, 0))
        if self.recovery_code_display:
            ttk.Label(
                footer, text=f"Código de recuperação: {self.recovery_code_display}",
                font=("Consolas", 9, "bold"), foreground="#7A3E00"
            ).pack(side=tk.RIGHT, padx=(8, 0))
            ttk.Label(
                footer, text="Guarde este código num local seguro.",
                font=("Arial", 8), foreground="#64748B"
            ).pack(side=tk.RIGHT)

        # Atualizar sugestões inicialmente
        self.atualizar_sugestoes()

    # -----------------------------
    # Menu (Arquivo + Configurações)
    # -----------------------------
    def criar_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # Menu Arquivo
        menu_arquivo = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Arquivo", menu=menu_arquivo)
        menu_arquivo.add_command(label="Editar Dados", command=self._protected(self.editar_dados, 'editar'))
        menu_arquivo.add_command(label="Eliminar Dados", command=self._protected(self.eliminar_dados, 'eliminar'))
        menu_arquivo.add_separator()
        menu_arquivo.add_command(label="Imprimir Resultado (saída impressora)", command=self.imprimir_resultado)
        menu_arquivo.add_separator()
        menu_arquivo.add_command(label="Criar cópia de segurança", command=self.criar_backup_manual)
        menu_arquivo.add_command(label="Restaurar cópia de segurança", command=self.restaurar_backup)
        menu_arquivo.add_command(label="Verificar auditoria", command=self.verificar_auditoria)
        menu_arquivo.add_separator()
        menu_arquivo.add_command(label="Sair", command=self.root.quit)

        # Menu Configurações (à direita do Arquivo)
        menu_config = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Configurações", menu=menu_config)
        menu_config.add_command(label="Alterar senha (operação)", command=self.alterar_senha_operacao)
        menu_config.add_command(label="Alterar usuário e senha (login)", command=self.alterar_credenciais)

    # -----------------------------
    # Utilitários de proteção por senha de operação
    # -----------------------------
    def _protected(self, func, operation_key):
        # Retorna uma função wrapper que pede a senha de operação antes de executar
        def wrapper(*args, **kwargs):
            op_passwords = self.credentials.get("operation_passwords", {})
            required = op_passwords.get(operation_key, "000")
            senha = simpledialog.askstring("Senha", "Digite a senha de operação:", show='*', parent=self.root)
            if senha is None:
                return
            if _verify_password(senha, required):
                self.registrar_auditoria("operation_authorized", {"operation": operation_key})
                return func(*args, **kwargs)
            else:
                self.registrar_auditoria("operation_denied", {"operation": operation_key})
                messagebox.showerror("Erro", "Senha de operação incorreta!")
        return wrapper

    # -----------------------------
    # Pesquisa / sugestões
    # -----------------------------
    def _limpar_resultados(self):
        self.resultados_text.config(state=tk.NORMAL)
        self.resultados_text.delete("1.0", tk.END)
        self.resultados_text.config(state=tk.DISABLED)

    def atualizar_sugestoes(self, event=None):
        termo = self.busca_entry.get().strip().casefold()
        self.lista_sugestoes.delete(0, tk.END)

        # Ao apagar todo o texto, ocultar sugestões e limpar resultados anteriores.
        if not termo:
            self.lista_sugestoes.pack_forget()
            self._limpar_resultados()
            return

        if not self.lista_sugestoes.winfo_manager():
            self.lista_sugestoes.pack(fill=tk.X, pady=6, before=self.resultados_text.master)

        pessoas = sorted(
            self.dados.get("pessoas", []),
            key=lambda p: str(p.get("nome", "")).casefold()
        )
        for pessoa in pessoas:
            nome = str(pessoa.get("nome", "")).strip()
            processo = str(pessoa.get("processo", "")).strip()
            if nome.casefold().startswith(termo) or processo.casefold().startswith(termo):
                self.lista_sugestoes.insert(tk.END, f"{nome} | Processo: {processo}")

        self.lista_sugestoes.configure(
            background="#D9EEFF", foreground="#111111",
            selectbackground="#7ED957", selectforeground="#111111",
            font=("Arial", 12), activestyle="dotbox"
        )

    def _formatar_resultados(self, encontrados):
        separador = "-" * 36
        return ("\n" + separador + "\n").join(
            f"Nome: {nome}\nProcesso: {processo}"
            for nome, processo in encontrados
        )

    def executar_pesquisa(self):
        termo = self.busca_entry.get().strip()
        if not termo:
            self._limpar_resultados()
            self.lista_sugestoes.delete(0, tk.END)
            self.lista_sugestoes.pack_forget()
            return

        encontrados = []
        for pessoa in sorted(self.dados.get("pessoas", []), key=lambda p: str(p.get("nome", "")).casefold()):
            nome = str(pessoa.get("nome", "")).strip()
            processo = str(pessoa.get("processo", "")).strip()
            if nome.casefold().startswith(termo.casefold()) or processo.casefold().startswith(termo.casefold()):
                encontrados.append((nome, processo))

        self.resultados_text.config(
            state=tk.NORMAL, background="#D9EEFF",
            foreground="#111111", font=("Arial", 12)
        )
        self.resultados_text.delete("1.0", tk.END)
        if not encontrados:
            texto = "Nenhum resultado encontrado."
            historico = texto
        else:
            texto = self._formatar_resultados(encontrados)
            historico = texto

        self.resultados_text.insert(tk.END, texto)
        self.resultados_text.config(state=tk.DISABLED)
        self.adicionar_ao_historico(termo, historico)

    def selecionar_sugestao(self, event=None):
        sel = self.lista_sugestoes.curselection()
        if not sel:
            return
        selected = self.lista_sugestoes.get(sel[0])
        if "| Processo:" not in selected:
            return
        nome, processo = [parte.strip() for parte in selected.split("| Processo:", 1)]
        for pessoa in self.dados.get("pessoas", []):
            if (str(pessoa.get("nome", "")).strip().casefold() == nome.casefold()
                    and str(pessoa.get("processo", "")).strip().casefold() == processo.casefold()):
                encontrados = [(str(p.get("nome", "")).strip(), str(p.get("processo", "")).strip())
                               for p in [pessoa]]
                texto = self._formatar_resultados(encontrados)
                self.mostrar_resultado(pessoa)
                self.adicionar_ao_historico(self.busca_entry.get().strip(), texto)
                break

    def mostrar_resultado(self, pessoa):
        info = self._formatar_resultados([(
            str(pessoa.get("nome", "")).strip(),
            str(pessoa.get("processo", "")).strip()
        )])
        self.resultados_text.config(state=tk.NORMAL)
        self.resultados_text.delete("1.0", tk.END)
        self.resultados_text.insert(tk.END, info)
        self.resultados_text.config(state=tk.DISABLED)

    # -----------------------------
    # Adicionar / editar / eliminar
    # -----------------------------
    def adicionar_registro(self):
        top = tk.Toplevel(self.root)
        top.title("Adicionar Novo Registro")
        top.geometry("420x300")
        top.transient(self.root)
        top.grab_set()
        nome_var = tk.StringVar()
        processo_var = tk.StringVar()

        ttk.Label(top, text="Nome:").pack(pady=(18, 6))
        nome_entry = ttk.Entry(top, textvariable=nome_var, width=40)
        nome_entry.pack()
        ttk.Label(top, text="Nº Processo:").pack(pady=(10, 6))
        processo_entry = ttk.Entry(top, textvariable=processo_var, width=40)
        processo_entry.pack()

        def salvar():
            nome = nome_var.get().strip()
            processo = processo_var.get().strip()
            if not nome or not processo:
                messagebox.showerror("Erro", "Todos os campos são obrigatórios!", parent=top)
                return
            # Só é duplicado quando nome E processo coincidem.
            duplicado = any(
                str(p.get("nome", "")).strip().casefold() == nome.casefold()
                and str(p.get("processo", "")).strip().casefold() == processo.casefold()
                for p in self.dados.get("pessoas", [])
            )
            if duplicado:
                messagebox.showwarning(
                    "Registo já existente",
                    f"Já existe um registo com o nome «{nome}» e o processo «{processo}».",
                    parent=top
                )
                return
            self.dados.setdefault("pessoas", []).append({"nome": nome, "processo": processo})
            self.salvar_dados()
            self.registrar_auditoria("record_created", {"name": nome[:120], "process": processo[:80]})
            messagebox.showinfo("Sucesso", "Registo adicionado com sucesso!", parent=top)
            top.destroy()
            self.atualizar_sugestoes()

        ttk.Button(top, text="Salvar", command=salvar).pack(pady=18)
        nome_entry.focus_set()
        nome_entry.bind("<Return>", lambda e: (processo_entry.focus_set(), "break")[1])
        processo_entry.bind("<Return>", lambda e: (salvar(), "break")[1])

    def editar_dados(self):
        pessoas = self.dados.get("pessoas", [])
        if not pessoas:
            messagebox.showinfo("Info", "Não há dados para editar.")
            return
        top = tk.Toplevel(self.root)
        top.title("Editar Dados")
        top.geometry("520x420")
        ttk.Label(top, text="Selecione a pessoa para editar:").pack(pady=(14, 6))
        lista_pessoas = tk.Listbox(top, height=12, selectmode=tk.SINGLE, font=("Arial", 11))
        for pessoa in pessoas:
            lista_pessoas.insert(tk.END, f"{pessoa.get('nome', '')} - {pessoa.get('processo', '')}")
        lista_pessoas.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)

        def editar_selecionado():
            sel = lista_pessoas.curselection()
            if not sel:
                messagebox.showwarning("Aviso", "Selecione uma pessoa para editar.", parent=top)
                return
            index = sel[0]
            pessoa = self.dados["pessoas"][index]
            top_ed = tk.Toplevel(top)
            top_ed.title("Editar Pessoa")
            top_ed.geometry("420x320")
            nome_var = tk.StringVar(value=pessoa.get("nome", ""))
            processo_var = tk.StringVar(value=pessoa.get("processo", ""))
            ttk.Label(top_ed, text="Nome:").pack(pady=(18, 6))
            nome_entry = ttk.Entry(top_ed, textvariable=nome_var, width=40)
            nome_entry.pack()
            ttk.Label(top_ed, text="Nº Processo:").pack(pady=(10, 6))
            processo_entry = ttk.Entry(top_ed, textvariable=processo_var, width=40)
            processo_entry.pack()

            def salvar_edicao():
                nome = nome_var.get().strip()
                processo = processo_var.get().strip()
                if not nome or not processo:
                    messagebox.showerror("Erro", "Todos os campos são obrigatórios!", parent=top_ed)
                    return
                for i, p in enumerate(self.dados["pessoas"]):
                    if i != index and str(p.get("nome", "")).strip().casefold() == nome.casefold() and str(p.get("processo", "")).strip().casefold() == processo.casefold():
                        messagebox.showerror("Duplicado", "Já existe um registo com este nome e processo.", parent=top_ed)
                        return
                self.dados["pessoas"][index]["nome"] = nome
                self.dados["pessoas"][index]["processo"] = processo
                self.salvar_dados()
                self.registrar_auditoria("record_updated", {"name": nome[:120], "process": processo[:80]})
                messagebox.showinfo("Sucesso", "Dados atualizados com sucesso!", parent=top_ed)
                top_ed.destroy()
                top.destroy()
                self.atualizar_sugestoes()

            ttk.Button(top_ed, text="Salvar", command=salvar_edicao).pack(pady=18)
            nome_entry.focus_set()

        ttk.Button(top, text="Editar Selecionado", command=editar_selecionado).pack(pady=10)

    def eliminar_dados(self):
        pessoas = self.dados.get("pessoas", [])
        if not pessoas:
            messagebox.showinfo("Info", "Não há dados para eliminar.")
            return
        top = tk.Toplevel(self.root)
        top.title("Eliminar Dados")
        top.geometry("560x460")
        ttk.Label(top, text="Selecione vários registos com Ctrl + clique:").pack(pady=(14, 6))
        lista_pessoas = tk.Listbox(top, height=14, selectmode=tk.EXTENDED,
                                   exportselection=False, font=("Arial", 11))
        for pessoa in pessoas:
            lista_pessoas.insert(tk.END, f"{pessoa.get('nome', '')} - {pessoa.get('processo', '')}")
        lista_pessoas.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)

        def eliminar_selecionados():
            indices = list(lista_pessoas.curselection())
            if not indices:
                messagebox.showwarning("Aviso", "Selecione um ou mais registos.", parent=top)
                return
            nomes = [f"{pessoas[i].get('nome', '')} ({pessoas[i].get('processo', '')})" for i in indices]
            if not messagebox.askyesno(
                "Confirmar eliminação",
                f"Tem certeza de que deseja eliminar {len(indices)} registo(s)?\n\n"
                + "\n".join(nomes[:12]) + ("\n..." if len(nomes) > 12 else ""),
                parent=top
            ):
                return
            # Apagar do fim para o início para não deslocar os índices ainda por remover.
            for index in sorted(indices, reverse=True):
                del self.dados["pessoas"][index]
            self.salvar_dados()
            self.registrar_auditoria("records_deleted", {"count": len(indices), "records": nomes[:50]})
            messagebox.showinfo("Sucesso", f"{len(indices)} registo(s) eliminado(s).", parent=top)
            top.destroy()
            self.atualizar_sugestoes()
            self.resultados_text.config(state=tk.NORMAL)
            self.resultados_text.delete("1.0", tk.END)
            self.resultados_text.config(state=tk.DISABLED)

        buttons = ttk.Frame(top)
        buttons.pack(fill=tk.X, padx=12, pady=10)
        ttk.Button(buttons, text="Eliminar selecionados", command=eliminar_selecionados).pack(side=tk.LEFT)
        ttk.Button(buttons, text="Cancelar", command=top.destroy).pack(side=tk.RIGHT)

    def importar_dados(self):
        filetypes = [
            ("Excel", "*.xlsx *.xls"),
            ("CSV", "*.csv"),
            ("Texto", "*.txt"),
            ("Todos os ficheiros", "*.*")
        ]
        path = filedialog.askopenfilename(
            title="Selecionar ficheiro para importar", filetypes=filetypes, parent=self.root
        )
        if not path:
            return
        ext = os.path.splitext(path)[1].lower()
        imported = []

        def normalizar(valor):
            if valor is None:
                return ""
            texto = str(valor).strip()
            return "" if texto.casefold() in ("nan", "none") else texto

        try:
            if ext in (".xls", ".xlsx"):
                try:
                    import pandas as pd
                except ImportError:
                    messagebox.showerror(
                        "Dependência em falta",
                        "Para importar Excel, instala as dependências com: pip install pandas openpyxl xlrd",
                        parent=self.root
                    )
                    return
                excel = pd.ExcelFile(path)
                folhas = list(excel.sheet_names)
                if not folhas:
                    messagebox.showwarning("Excel vazio", "O ficheiro não contém folhas.", parent=self.root)
                    return

                # O utilizador escolhe uma ou várias folhas; existe também Selecionar todas.
                escolha = {"folhas": None}
                top = tk.Toplevel(self.root)
                top.title("Escolher folhas do Excel")
                top.geometry("440x380")
                top.transient(self.root)
                top.grab_set()
                ttk.Label(
                    top,
                    text="Escolha a(s) planilha(s) que pretende importar:",
                    font=("Arial", 10, "bold")
                ).pack(anchor=tk.W, padx=12, pady=(12, 6))
                lista_folhas = tk.Listbox(top, selectmode=tk.EXTENDED, exportselection=False, height=12)
                for folha in folhas:
                    lista_folhas.insert(tk.END, folha)
                lista_folhas.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)

                def selecionar_todas():
                    lista_folhas.selection_set(0, tk.END)

                def confirmar_folhas():
                    indices = lista_folhas.curselection()
                    if not indices:
                        messagebox.showwarning("Seleção necessária", "Escolha pelo menos uma planilha.", parent=top)
                        return
                    escolha["folhas"] = [folhas[i] for i in indices]
                    top.destroy()

                botoes = ttk.Frame(top)
                botoes.pack(fill=tk.X, padx=12, pady=10)
                ttk.Button(botoes, text="Selecionar todas", command=selecionar_todas).pack(side=tk.LEFT)
                ttk.Button(botoes, text="Importar selecionadas", command=confirmar_folhas).pack(side=tk.RIGHT)
                top.wait_window()
                if escolha["folhas"] is None:
                    return

                for folha in escolha["folhas"]:
                    # Procura os cabeçalhos nas primeiras 30 linhas e ignora colunas vazias à volta.
                    bruto = pd.read_excel(excel, sheet_name=folha, header=None, dtype=str)
                    cabecalho_linha = None
                    indice_processo = indice_nome = None
                    for linha_idx in range(min(len(bruto), 30)):
                        valores = [normalizar(v) for v in bruto.iloc[linha_idx].tolist()]
                        processo_idx = nome_idx = None
                        for col_idx, valor in enumerate(valores):
                            norm = _normalizar_cabecalho_excel(valor)
                            if norm in {"processo", "numero processo", "numero do processo",
                                        "numero de processo", "n processo", "no processo",
                                        "no do processo", "no de processo", "nº processo",
                                        "nº do processo", "nº de processo", "num processo",
                                        "n do processo", "n de processo"}:
                                processo_idx = col_idx
                            elif norm in {"nome", "nome completo"}:
                                nome_idx = col_idx
                        if processo_idx is not None and nome_idx is not None and processo_idx < nome_idx:
                            cabecalho_linha, indice_processo, indice_nome = linha_idx, processo_idx, nome_idx
                            break
                    if cabecalho_linha is None:
                        messagebox.showerror(
                            "Formato inválido",
                            f"Não encontrei os cabeçalhos de processo e nome na planilha «{folha}».\n\n"
                            "São aceites «Nº PROCESSO», «Número de Processo» ou «processo», seguidos de «NOME», "
                            "mesmo que existam colunas vazias à volta.",
                            parent=self.root
                        )
                        return
                    for linha_idx in range(cabecalho_linha + 1, len(bruto)):
                        row = bruto.iloc[linha_idx]
                        processo = normalizar(row.iloc[indice_processo]) if indice_processo < len(row) else ""
                        nome = normalizar(row.iloc[indice_nome]) if indice_nome < len(row) else ""
                        if nome and processo:
                            imported.append({"nome": nome, "processo": processo})
            elif ext == ".csv":
                import csv
                with open(path, "r", newline="", encoding="utf-8-sig") as csvfile:
                    rows = list(csv.reader(csvfile))
                if rows and [c.strip().casefold() for c in rows[0][:2]] == ["processo", "nome"]:
                    rows = rows[1:]
                for row in rows:
                    if len(row) >= 2:
                        processo, nome = normalizar(row[0]), normalizar(row[1])
                        if nome and processo:
                            imported.append({"nome": nome, "processo": processo})
            elif ext == ".txt":
                with open(path, "r", encoding="utf-8-sig") as file:
                    for line in file:
                        line = line.strip()
                        if not line:
                            continue
                        separator = ";" if ";" in line else "," if "," in line else "|"
                        parts = [p.strip() for p in line.split(separator, 1)]
                        if len(parts) == 2 and parts[0].casefold() != "processo":
                            processo, nome = normalizar(parts[0]), normalizar(parts[1])
                            if nome and processo:
                                imported.append({"nome": nome, "processo": processo})
            else:
                messagebox.showerror("Formato não suportado", "Escolhe um ficheiro Excel (.xlsx/.xls), CSV ou TXT.", parent=self.root)
                return
        except Exception as e:
            messagebox.showerror("Erro na importação", f"Não foi possível importar os dados:\n{e}", parent=self.root)
            return

        existentes = {
            (str(p.get("nome", "")).strip().casefold(), str(p.get("processo", "")).strip().casefold())
            for p in self.dados.get("pessoas", [])
        }
        adicionados = 0
        ignorados = 0
        for item in imported:
            nome, processo = item["nome"].strip(), item["processo"].strip()
            chave = (nome.casefold(), processo.casefold())
            if not nome or not processo or chave in existentes:
                ignorados += 1
                continue
            self.dados.setdefault("pessoas", []).append({"nome": nome, "processo": processo})
            existentes.add(chave)
            adicionados += 1
        if adicionados:
            self.salvar_dados()
        self.registrar_auditoria("data_imported", {"added": adicionados, "ignored": ignorados, "source_extension": ext})
        self.atualizar_sugestoes()
        messagebox.showinfo(
            "Importação concluída",
            f"Registos adicionados: {adicionados}\nRegistos ignorados (vazios ou duplicados): {ignorados}",
            parent=self.root
        )

    def mostrar_historico(self):
        if not self.historico:
            messagebox.showinfo("Info", "Não há histórico de pesquisas.")
            return
        top = tk.Toplevel(self.root)
        top.title("Histórico de Pesquisas")
        top.geometry("900x520")
        main_frame = ttk.Frame(top)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        ttk.Label(main_frame, text="Histórico de Pesquisas:", font=('Arial', 10, 'bold')).pack(anchor=tk.W)
        historico_text = tk.Text(main_frame, height=20, width=100)
        scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=historico_text.yview)
        historico_text.configure(yscrollcommand=scrollbar.set)
        historico_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Mostrar do mais recente para o mais antigo
        for registro in reversed(self.historico):
            historico_text.insert(tk.END, f"{registro['data']} - Usuário: {registro.get('usuario','-')} - Termo: {registro['termo']}\n")
            historico_text.insert(tk.END, f"Resultado: {registro['resultado']}\n")
            historico_text.insert(tk.END, "-"*80 + "\n")
        historico_text.config(state=tk.DISABLED)

        # Calcular última vez que o usuário atual usou
        ultimos = [r for r in self.historico if r.get('usuario') == self.current_user]
        last_used = ultimos[-1]['data'] if ultimos else "Nunca"
        ttk.Label(main_frame, text=f"Último uso por {self.current_user}: {last_used}").pack(anchor=tk.W, pady=(8,0))

        # Botões
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        def limpar_historico():
            # pede senha de operação 'limpar_historico'
            senha_req = self.credentials.get("operation_passwords", {}).get("limpar_historico", "000")
            senha = simpledialog.askstring("Senha", "Digite a senha para limpar o histórico:", show='*', parent=top)
            if senha is None:
                return
            if _verify_password(senha, senha_req):
                if messagebox.askyesno("Confirmar", "Tem certeza que deseja limpar o histórico?"):
                    self.historico = []
                    self.salvar_historico()
                    self.registrar_auditoria("search_history_cleared")
                    messagebox.showinfo("Sucesso", "Histórico limpo com sucesso!")
                    top.destroy()
            else:
                messagebox.showerror("Erro", "Senha incorreta!")
        ttk.Button(btn_frame, text="Limpar", command=limpar_historico).pack(side=tk.LEFT, padx=6)
        ttk.Button(btn_frame, text="Fechar", command=top.destroy).pack(side=tk.RIGHT, padx=6)

    # -----------------------------
    # Imprimir resultado
    # -----------------------------
    def imprimir_resultado(self):
        self.resultados_text.config(state=tk.NORMAL)
        txt = self.resultados_text.get("1.0", tk.END).strip()
        self.resultados_text.config(state=tk.DISABLED)
        if not txt or txt == "Nenhum resultado encontrado.":
            messagebox.showinfo("Imprimir", "Não há resultados para imprimir.")
            return
        try:
            # Um ficheiro temporário real é enviado à fila de impressão do sistema.
            with tempfile.NamedTemporaryFile(
                delete=False, suffix=".txt", prefix="livro_cadastro_", mode="w",
                encoding="utf-8-sig", newline="\n"
            ) as tmp:
                tmp.write("LIVRO DE CADASTRO\n")
                tmp.write("=" * 60 + "\n\n")
                tmp.write(txt)
                tmp.write("\n\nImpresso em: " + datetime.now().strftime("%d/%m/%Y %H:%M:%S") + "\n")
                temp_path = tmp.name

            system = platform.system()
            if system == "Windows":
                # Usa o verbo Print do Windows e a aplicação associada ao .txt.
                os.startfile(temp_path, "print")
                messagebox.showinfo(
                    "Impressão enviada",
                    "O documento foi enviado ao comando de impressão do Windows. "
                    "Confirma a fila da impressora para verificar o estado."
                )
            elif system == "Darwin":
                resultado = subprocess.run(["lp", temp_path], capture_output=True, text=True, timeout=30)
                if resultado.returncode != 0:
                    raise RuntimeError(resultado.stderr.strip() or "O comando lp falhou.")
                messagebox.showinfo("Impressão enviada", "O documento foi enviado à fila de impressão.")
            else:
                comando = "lp" if subprocess.call(["sh", "-c", "command -v lp >/dev/null 2>&1"]) == 0 else "lpr"
                resultado = subprocess.run([comando, temp_path], capture_output=True, text=True, timeout=30)
                if resultado.returncode != 0:
                    raise RuntimeError(resultado.stderr.strip() or f"O comando {comando} falhou.")
                messagebox.showinfo("Impressão enviada", "O documento foi enviado à fila de impressão.")
        except FileNotFoundError:
            messagebox.showerror(
                "Impressora indisponível",
                "Não foi encontrado um comando de impressão ou uma aplicação associada. "
                "Verifica se a impressora está instalada e definida no sistema."
            )
        except Exception as e:
            messagebox.showerror("Erro de impressão", f"Não foi possível enviar o documento para impressão:\n{e}")

    def alterar_senha_operacao(self):
        # Janela para escolher qual senha de operação alterar
        top = tk.Toplevel(self.root)
        top.title("Alterar Senha de Operação")
        top.geometry("420x320")
        ttk.Label(top, text="Escolha a operação cuja senha deseja alterar:").pack(pady=(16,8))
        options = ["editar", "eliminar", "novo", "importar", "limpar_historico"]
        listbox = tk.Listbox(top, height=6)
        for opt in options:
            listbox.insert(tk.END, opt)
        listbox.pack(padx=12, pady=6, fill=tk.X)

        def alterar():
            sel = listbox.curselection()
            if not sel:
                messagebox.showwarning("Aviso", "Selecione uma opção.")
                return
            key = options[sel[0]]
            # antes de permitir alterar, pedir credenciais de login atual
            user = simpledialog.askstring("Confirmação", "Digite o usuário atual:", parent=top)
            if user is None:
                return
            pwd = simpledialog.askstring("Confirmação", "Digite a senha atual:", show='*', parent=top)
            if pwd is None:
                return
            if user != self.credentials.get("login_user") or not _verify_password(pwd, self.credentials.get("login_pass")):
                messagebox.showerror("Erro", "Usuário ou senha de confirmação incorretos.")
                return
            new_pwd = simpledialog.askstring("Nova senha", f"Digite a nova senha para operação '{key}':", show='*', parent=top)
            if new_pwd is None:
                return
            if len(new_pwd) < 8:
                messagebox.showwarning("Senha fraca", "Utiliza pelo menos 8 caracteres.", parent=top)
                return
            self.credentials["operation_passwords"][key] = _password_record(new_pwd)
            self.save_credentials()
            self.registrar_auditoria("operation_password_changed", {"operation": key})
            messagebox.showinfo("Sucesso", f"Senha da operação '{key}' alterada com sucesso.")
            top.destroy()

        ttk.Button(top, text="Alterar", command=alterar).pack(pady=12)

    def alterar_credenciais(self):
        # Alterar usuário e senha de login (para próximos logins)
        top = tk.Toplevel(self.root)
        top.title("Alterar Usuário e Senha (Login)")
        top.geometry("420x320")
        ttk.Label(top, text="Para alterar as credenciais de login confirme os atuais:").pack(pady=(12,8))

        user_current = simpledialog.askstring("Usuário atual", "Digite seu usuário atual:", parent=top)
        if user_current is None:
            top.destroy(); return
        pass_current = simpledialog.askstring("Senha atual", "Digite sua senha atual:", show='*', parent=top)
        if pass_current is None:
            top.destroy(); return
        if user_current != self.credentials.get("login_user") or not _verify_password(pass_current, self.credentials.get("login_pass")):
            messagebox.showerror("Erro", "Usuário ou senha atual incorretos.")
            top.destroy(); return
        # pedir novos
        new_user = simpledialog.askstring("Novo usuário", "Digite novo usuário:", parent=top)
        if new_user is None:
            top.destroy(); return
        new_pass = simpledialog.askstring("Nova senha", "Digite nova senha (mínimo 8 caracteres):", show='*', parent=top)
        if new_pass is None:
            top.destroy(); return
        if not new_user.strip() or len(new_pass) < 8:
            messagebox.showwarning("Dados inválidos", "Indica um utilizador e uma palavra-passe com pelo menos 8 caracteres.", parent=top)
            top.destroy(); return
        self.credentials["login_user"] = new_user.strip()
        self.credentials["login_pass"] = _password_record(new_pass)
        self.save_credentials()
        self.registrar_auditoria("login_credentials_changed")
        messagebox.showinfo("Sucesso", "Credenciais de login alteradas com sucesso. Irá utilizar as novas credenciais no próximo login.")
        top.destroy()

# -----------------------------
# Execução
# -----------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = ConsultaApp(root)
    root.mainloop()
