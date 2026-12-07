import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import json
import os
from datetime import datetime
import platform
import tempfile
import subprocess


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DADOS_FILE = os.path.join(BASE_DIR, "C:/Users/HP/Programação/Tabela/dados.json")
HISTORICO_FILE = os.path.join(BASE_DIR, "C:/Users/HP/Programação/Tabela/data/historico.json")
CREDENTIALS_FILE = os.path.join(BASE_DIR, "C:/Users/HP/Programação/Tabela/data/credentials.json")

# Coloca aqui o caminho da imagem da empresa (ex: r"C:/minha_empresa/logo.png") ou deixa "" para não mostrar.
COMPANY_IMAGE_PATH = "C:/Users/HP/Programação/Tabela/assets/igca.png"  #  CAMINHO DA IMAGEM AQUI se desejar

# Função utilitária para garantir ficheiros iniciais
def ensure_files_exist():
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
            "login_pass": "Admin123",
            "operation_passwords": {
                "editar": "000",
                "eliminar": "000",
                "novo": "000",
                "importar": "000",
                "limpar_historico": "000"
            }
        }
        with open(CREDENTIALS_FILE, 'w', encoding='utf-8') as f:
            json.dump(cred, f, indent=2, ensure_ascii=False)

ensure_files_exist()

class ConsultaApp:
    def __init__(self, root):
        self.root = root
        self.root.geometry("900x650")
        self.load_credentials()
        self.dados = self.carregar_dados()
        self.historico = self.carregar_historico()
        self.current_user = None
        self.setup_interface_login()
        try:
            self.root.iconbitmap(os.path.join(BASE_DIR, "C:/Users/HP/Programação/Tabela/assets/Logo.ico"))
        except:
            pass

    # -----------------------------
    # Carregamento / salvamento
    # -----------------------------
    def load_credentials(self):
        with open(CREDENTIALS_FILE, 'r', encoding='utf-8') as f:
            self.credentials = json.load(f)

    def save_credentials(self):
        with open(CREDENTIALS_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.credentials, f, indent=2, ensure_ascii=False)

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
        # ordenar alfabeticamente por nome antes de salvar
        self.dados["pessoas"].sort(key=lambda x: x["nome"].lower())
        with open(DADOS_FILE, 'w', encoding='utf-8') as f:
            json.dump(self.dados, f, indent=2, ensure_ascii=False)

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

    # -----------------------------
    # Login
    # -----------------------------
    def setup_interface_login(self):
        for w in self.root.winfo_children():
            w.destroy()
        self.root.title("Sistema de Consulta - Login")
        frame = ttk.Frame(self.root, padding=20)
        frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        ttk.Label(frame, text="Usuário:").grid(row=0, column=0, pady=5, sticky=tk.W)
        self.user_entry = ttk.Entry(frame, width=30)
        self.user_entry.grid(row=0, column=1, pady=5)

        ttk.Label(frame, text="Senha:").grid(row=1, column=0, pady=5, sticky=tk.W)
        self.senha_entry = ttk.Entry(frame, show="*", width=30)
        self.senha_entry.grid(row=1, column=1, pady=5)

        ttk.Button(frame, text="Entrar", command=self.verificar_login).grid(row=2, column=0, columnspan=2, pady=15)

        self.user_entry.focus()
        self.root.bind('<Return>', lambda e: self.verificar_login())

    def verificar_login(self):
        user = self.user_entry.get().strip()
        senha = self.senha_entry.get().strip()
        if user == self.credentials.get("login_user") and senha == self.credentials.get("login_pass"):
            self.current_user = user
            self.root.unbind('<Return>')
            self.setup_interface_principal()
            messagebox.showinfo("Bem-vindo", f"Bem-vindo {self.current_user}")
        else:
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
        title_label.configure(foreground="blue")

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

        # Botão de pesquisa com ícone/emoji
        btn_search = ttk.Button(search_frame, text="🔎", width=3, command=self.executar_pesquisa)
        btn_search.pack(side=tk.LEFT, padx=6)

        # Lista de sugestões (somente nomes/processos que começam com o termo)
        self.lista_sugestoes = tk.Listbox(main_frame, height=6)
        self.lista_sugestoes.pack(fill=tk.X, pady=6)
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

        # Marca d'água
        marca_agua = ttk.Label(main_frame, text="@Ipboy", font=('Arial', 8, 'italic'))
        marca_agua.pack(side=tk.RIGHT, anchor=tk.SE)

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
            if senha == required:
                return func(*args, **kwargs)
            else:
                messagebox.showerror("Erro", "Senha de operação incorreta!")
        return wrapper

    # -----------------------------
    # Pesquisa / sugestões
    # -----------------------------
    def atualizar_sugestoes(self, event=None):
        termo = self.busca_entry.get().strip().lower()
        self.lista_sugestoes.delete(0, tk.END)
        if not termo:
            return
        for pessoa in self.dados.get("pessoas", []):
            nome = pessoa.get("nome", "")
            processo = str(pessoa.get("processo", ""))
            # Filtrar só por INÍCIO (startswith) conforme pedido
            if nome.lower().startswith(termo) or processo.lower().startswith(termo):
                display = f"{nome} | Processo: {processo}"
                self.lista_sugestoes.insert(tk.END, display)

    def executar_pesquisa(self):
        termo = self.busca_entry.get().strip()
        if not termo:
            messagebox.showinfo("Info", "Digite um termo para pesquisar.")
            return
        encontrados = []
        for pessoa in self.dados.get("pessoas", []):
            nome = pessoa.get("nome", "")
            processo = str(pessoa.get("processo", ""))
            if nome.lower().startswith(termo.lower()) or processo.lower().startswith(termo.lower()):
                encontrados.append(f"{nome} - {processo}")
        if not encontrados:
            self.resultados_text.config(state=tk.NORMAL)
            self.resultados_text.delete(1.0, tk.END)
            self.resultados_text.insert(tk.END, "Nenhum resultado encontrado.")
            self.resultados_text.config(state=tk.DISABLED)
            self.adicionar_ao_historico(termo, "Nenhum resultado")
            return
        # Mostrar primeiros encontrados (ou todos)
        texto = "\n".join(encontrados)
        self.resultados_text.config(state=tk.NORMAL)
        self.resultados_text.delete(1.0, tk.END)
        self.resultados_text.insert(tk.END, texto)
        self.resultados_text.config(state=tk.DISABLED)
        self.adicionar_ao_historico(termo, ", ".join(encontrados))

    def selecionar_sugestao(self, event):
        sel = self.lista_sugestoes.curselection()
        if not sel:
            return
        selected = self.lista_sugestoes.get(sel[0])
        # o formato é "Nome | Processo: X"
        if "| Processo:" in selected:
            parts = selected.split("| Processo:")
            nome = parts[0].strip()
            processo = parts[1].strip()
        else:
            # fallback
            nome = selected
            processo = ""
        for pessoa in self.dados.get("pessoas", []):
            if pessoa.get("nome") == nome and str(pessoa.get("processo")) == processo:
                self.mostrar_resultado(pessoa)
                self.adicionar_ao_historico(self.busca_entry.get(), f"{pessoa['nome']} - {pessoa['processo']}")
                break

    def mostrar_resultado(self, pessoa):
        info = f"Nome: {pessoa.get('nome')}\nProcesso: {pessoa.get('processo')}\n"
        self.resultados_text.config(state=tk.NORMAL)
        self.resultados_text.delete(1.0, tk.END)
        self.resultados_text.insert(tk.END, info)
        self.resultados_text.config(state=tk.DISABLED)

    # -----------------------------
    # Adicionar / editar / eliminar
    # -----------------------------
    def adicionar_registro(self):
        top = tk.Toplevel(self.root)
        top.title("Adicionar Novo Registro")
        top.geometry("420x300")
        nome_var = tk.StringVar()
        processo_var = tk.StringVar()

        ttk.Label(top, text="Nome:").pack(pady=(18,6))
        nome_entry = ttk.Entry(top, textvariable=nome_var, width=40)
        nome_entry.pack()
        ttk.Label(top, text="Nº Processo:").pack(pady=(10,6))
        processo_entry = ttk.Entry(top, textvariable=processo_var, width=40)
        processo_entry.pack()

        def salvar():
            novo = {"nome": nome_var.get().strip(), "processo": processo_var.get().strip()}
            if not novo["nome"] or not novo["processo"]:
                messagebox.showerror("Erro", "Todos os campos são obrigatórios!")
                return
            # Verificar duplicados
            for p in self.dados["pessoas"]:
                if p["nome"].lower() == novo["nome"].lower() or str(p["processo"]).lower() == novo["processo"].lower():
                    messagebox.showerror("Erro", "Já existe um registo com este nome ou número de processo!")
                    return
            self.dados["pessoas"].append(novo)
            self.salvar_dados()
            messagebox.showinfo("Sucesso", "Registo adicionado com sucesso!")
            top.destroy()
            self.atualizar_sugestoes()

        ttk.Button(top, text="Salvar", command=salvar).pack(pady=18)

    def editar_dados(self):
        if not self.dados["pessoas"]:
            messagebox.showinfo("Info", "Não há dados para editar.")
            return
        top = tk.Toplevel(self.root)
        top.title("Editar Dados")
        top.geometry("520x420")
        ttk.Label(top, text="Selecione a pessoa para editar:").pack(pady=(14,6))
        lista_pessoas = tk.Listbox(top, height=12)
        for pessoa in self.dados["pessoas"]:
            lista_pessoas.insert(tk.END, f"{pessoa['nome']} - {pessoa['processo']}")
        lista_pessoas.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)

        def editar_selecionado():
            sel = lista_pessoas.curselection()
            if not sel:
                messagebox.showwarning("Aviso", "Selecione uma pessoa para editar.")
                return
            index = sel[0]
            pessoa = self.dados["pessoas"][index]
            top_ed = tk.Toplevel(top)
            top_ed.title("Editar Pessoa")
            top_ed.geometry("420x320")
            nome_var = tk.StringVar(value=pessoa["nome"])
            processo_var = tk.StringVar(value=pessoa["processo"])
            ttk.Label(top_ed, text="Nome:").pack(pady=(18,6))
            nome_entry = ttk.Entry(top_ed, textvariable=nome_var, width=40)
            nome_entry.pack()
            ttk.Label(top_ed, text="Nº Processo:").pack(pady=(10,6))
            processo_entry = ttk.Entry(top_ed, textvariable=processo_var, width=40)
            processo_entry.pack()

            def salvar_edicao():
                # evitar duplicados
                for i, p in enumerate(self.dados["pessoas"]):
                    if i != index and (p["nome"].lower() == nome_var.get().lower() or str(p["processo"]).lower() == processo_var.get().lower()):
                        messagebox.showerror("Erro", "Já existe outro registo com este nome ou número de processo!")
                        return
                self.dados["pessoas"][index]["nome"] = nome_var.get().strip()
                self.dados["pessoas"][index]["processo"] = processo_var.get().strip()
                self.salvar_dados()
                messagebox.showinfo("Sucesso", "Dados atualizados com sucesso!")
                top_ed.destroy()
                top.destroy()
                self.atualizar_sugestoes()
            ttk.Button(top_ed, text="Salvar", command=salvar_edicao).pack(pady=18)

        ttk.Button(top, text="Editar Selecionado", command=editar_selecionado).pack(pady=10)

    def eliminar_dados(self):
        if not self.dados["pessoas"]:
            messagebox.showinfo("Info", "Não há dados para eliminar.")
            return
        top = tk.Toplevel(self.root)
        top.title("Eliminar Dados")
        top.geometry("520x420")
        ttk.Label(top, text="Selecione a pessoa para eliminar:").pack(pady=(14,6))
        lista_pessoas = tk.Listbox(top, height=12)
        for pessoa in self.dados["pessoas"]:
            lista_pessoas.insert(tk.END, f"{pessoa['nome']} - {pessoa['processo']}")
        lista_pessoas.pack(fill=tk.BOTH, expand=True, padx=12, pady=6)

        def eliminar_selecionado():
            sel = lista_pessoas.curselection()
            if not sel:
                messagebox.showwarning("Aviso", "Selecione uma pessoa para eliminar.")
                return
            index = sel[0]
            pessoa = self.dados["pessoas"][index]
            if messagebox.askyesno("Confirmar", f"Tem certeza que deseja eliminar {pessoa['nome']}?"):
                del self.dados["pessoas"][index]
                self.salvar_dados()
                messagebox.showinfo("Sucesso", "Dados eliminados com sucesso!")
                top.destroy()
                self.atualizar_sugestoes()
        ttk.Button(top, text="Eliminar Selecionado", command=eliminar_selecionado).pack(pady=10)

    # -----------------------------
    # Importar dados (txt/csv/excel)
    # -----------------------------
    def importar_dados(self):
        # Abre diálogo de ficheiro
        filetypes = [
            ("Text files", "*.txt"),
            ("CSV files", "*.csv"),
            ("Excel files", "*.xls *.xlsx"),
            ("All files", "*.*")
        ]
        path = filedialog.askopenfilename(title="Selecionar ficheiro para importar", filetypes=filetypes, parent=self.root)
        if not path:
            return
        ext = os.path.splitext(path)[1].lower()
        imported = []
        try:
            if ext == ".txt":
                with open(path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        # formato processo;nome
                        if ";" in line:
                            processo, nome = [p.strip() for p in line.split(";",1)]
                        elif "," in line:
                            processo, nome = [p.strip() for p in line.split(",",1)]
                        else:
                            # se só tiver um valor, ignorar
                            continue
                        imported.append({"nome": nome, "processo": processo})
            elif ext == ".csv":
                import csv
                with open(path, newline='', encoding='utf-8') as csvfile:
                    reader = csv.reader(csvfile)
                    for row in reader:
                        if not row:
                            continue
                        # assume ordem processo,nome ou nome,processo - vamos tentar detectar
                        if len(row) >= 2:
                            a,b = row[0].strip(), row[1].strip()
                            # heurística: se o primeiro for numérico/começa por dígito consideramos processo primeiro
                            if a and a[0].isdigit():
                                processo, nome = a,b
                            else:
                                processo, nome = b,a
                            imported.append({"nome": nome, "processo": processo})
            elif ext in (".xls", ".xlsx"):
                try:
                    import pandas as pd
                except Exception:
                    messagebox.showwarning("Aviso", "Para importar ficheiros Excel é necessário ter instalada a biblioteca 'pandas'. Instala-a e tenta novamente.")
                    return
                df = pd.read_excel(path, dtype=str)
                # aceitar colunas em qualquer ordem: procurar colunas com 'nome' ou 'processo'
                cols = [c.lower() for c in df.columns]
                if 'nome' in cols and 'processo' in cols:
                    for _, row in df.iterrows():
                        imported.append({"nome": str(row['nome']).strip(), "processo": str(row['processo']).strip()})
                else:
                    # tomar as duas primeiras colunas como processo,nome ou nome,processo
                    for _, row in df.iterrows():
                        a = str(row.iloc[0]).strip()
                        b = str(row.iloc[1]).strip() if len(row) > 1 else ""
                        if a and a[0].isdigit():
                            processo, nome = a,b
                        else:
                            processo, nome = b,a
                        imported.append({"nome": nome, "processo": processo})
            else:
                messagebox.showerror("Erro", "Formato de ficheiro não suportado.")
                return
        except Exception as e:
            messagebox.showerror("Erro", f"Ocorreu um erro ao importar: {e}")
            return

        # Inserir importados na base, evitando duplicados
        count_added = 0
        for item in imported:
            nome = item.get("nome","").strip()
            processo = str(item.get("processo","")).strip()
            if not nome or not processo:
                continue
            exists = any((p["nome"].lower()==nome.lower() or str(p["processo"]).lower()==processo.lower()) for p in self.dados["pessoas"])
            if not exists:
                self.dados["pessoas"].append({"nome": nome, "processo": processo})
                count_added += 1
        self.salvar_dados()
        messagebox.showinfo("Importação", f"Importação concluída. Registos adicionados: {count_added}")
        self.atualizar_sugestoes()

    # -----------------------------
    # Histórico
    # -----------------------------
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
            if senha == senha_req:
                if messagebox.askyesno("Confirmar", "Tem certeza que deseja limpar o histórico?"):
                    self.historico = []
                    self.salvar_historico()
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
        # Pega texto do painel de resultados
        self.resultados_text.config(state=tk.NORMAL)
        txt = self.resultados_text.get(1.0, tk.END).strip()
        self.resultados_text.config(state=tk.DISABLED)
        if not txt:
            messagebox.showinfo("Info", "Não há resultado para imprimir.")
            return
        try:
            # criar ficheiro temporário
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".txt", mode='w', encoding='utf-8')
            tmp.write(txt)
            tmp.close()
            system = platform.system()
            if system == "Windows":
                # pedir ao windows para imprimir (usa a aplicação associada)
                try:
                    os.startfile(tmp.name, "print")
                    messagebox.showinfo("Imprimir", "Envio para impressora efetuado (Windows).")
                except Exception as e:
                    messagebox.showerror("Erro", f"Erro ao imprimir: {e}")
            else:
                # tenta usar lpr
                try:
                    subprocess.run(["lpr", tmp.name], check=True)
                    messagebox.showinfo("Imprimir", "Envio para impressora efetuado (Unix).")
                except Exception:
                    messagebox.showwarning("Aviso", "Impressão não suportada automaticamente neste SO. Abre o ficheiro temporário manualmente: " + tmp.name)
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao preparar impressão: {e}")

    # -----------------------------
    # Configurações - alterar senhas e credenciais
    # -----------------------------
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
            if user != self.credentials.get("login_user") or pwd != self.credentials.get("login_pass"):
                messagebox.showerror("Erro", "Usuário ou senha de confirmação incorretos.")
                return
            new_pwd = simpledialog.askstring("Nova senha", f"Digite a nova senha para operação '{key}':", show='*', parent=top)
            if new_pwd is None:
                return
            self.credentials["operation_passwords"][key] = new_pwd
            self.save_credentials()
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
        if user_current != self.credentials.get("login_user") or pass_current != self.credentials.get("login_pass"):
            messagebox.showerror("Erro", "Usuário ou senha atual incorretos.")
            top.destroy(); return
        # pedir novos
        new_user = simpledialog.askstring("Novo usuário", "Digite novo usuário:", parent=top)
        if new_user is None:
            top.destroy(); return
        new_pass = simpledialog.askstring("Nova senha", "Digite nova senha:", show='*', parent=top)
        if new_pass is None:
            top.destroy(); return
        self.credentials["login_user"] = new_user
        self.credentials["login_pass"] = new_pass
        self.save_credentials()
        messagebox.showinfo("Sucesso", "Credenciais de login alteradas com sucesso. Irá utilizar as novas credenciais no próximo login.")
        top.destroy()

# -----------------------------
# Execução
# -----------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = ConsultaApp(root)
    root.mainloop()
