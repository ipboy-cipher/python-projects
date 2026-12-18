# Livro de Cadastro

Aplicação desktop em Python para registar, pesquisar e gerir pessoas/processos através de uma interface gráfica Tkinter.

## Funcionalidades

- **Autenticação:** entrada com utilizador e palavra-passe; a tecla Enter submete o formulário quando apropriado.
- **Código de recuperação:** permite redefinir as credenciais caso o utilizador perca o acesso. O código pode permanecer visível no login e no rodapé da aplicação, acompanhado de um lembrete para o guardar num local seguro.
- **Novo registo:** adiciona um nome e o respetivo número de processo.
- **Pesquisa e sugestões:** procura nomes ou números de processo que começam pelo texto introduzido; a lupa ou a tecla Enter executam a pesquisa; as sugestões aparecem em lista limitada a quatro linhas.
- **Resultados organizados:** cada resultado mostra o nome e o número de processo em linhas separadas.
- **Importação:** importa dados de Excel (.xlsx/.xls), CSV e TXT. No Excel, procura os cabeçalhos equivalentes a processo e nome nas primeiras 30 linhas e ignora colunas vazias à volta dos dados.
- **Edição e eliminação:** permite atualizar ou remover registos mediante confirmação e senha de operação.
- **Histórico:** regista pesquisas com data, utilizador, termo e resultados.
- **Impressão:** envia os resultados atuais para o sistema de impressão.
- **Cópias de segurança:** cria cópias ZIP com manifesto e hashes SHA-256 dos ficheiros de dados; permite restaurar uma cópia.
- **Auditoria:** regista eventos numa cadeia de registos com hashes e permite verificar a integridade dessa cadeia.
- **Configurações:** permite alterar as credenciais de login e as senhas das operações.

## Requisitos

- Python 3.9 ou superior recomendado.
- Para importar Excel/CSV: `pandas`, `openpyxl` e `xlrd` (xlrd é necessário para alguns ficheiros .xls).
- Tkinter, normalmente incluído na instalação Python para Windows.

Instala as dependências:

```bash
python -m pip install pandas openpyxl xlrd
```

## Executar

Na pasta do projeto:

```bash
python cadastro.py
```

Na primeira execução, a aplicação cria os ficheiros de dados e as credenciais locais se ainda não existirem. Guarda os dados em ficheiros JSON na pasta de armazenamento configurada no código.

## Formato de Excel

O importador procura, nas primeiras 30 linhas, duas colunas na ordem processo → nome. Aceita cabeçalhos como:

| Nº PROCESSO | NOME |
|---|---|
| 3546-LA/23 | Empresa Jiang Peng |
| 3547-LA/23 | Consul.Nova-Comercio e Prestação de Serviços |

Também aceita nomes como `processo`, `Número de Processo`, `Nº do Processo` e `nome`, `nome completo`. Colunas vazias antes, entre ou depois dos dados não impedem a deteção, desde que os dois cabeçalhos sejam identificados na ordem correta. O importador lê os dados das colunas onde esses cabeçalhos foram encontrados.

## Segurança importante

- Altera as credenciais iniciais assim que possível; nunca uses credenciais predefinidas em ambiente real.
- As cópias ZIP não são encriptadas. Guarda-as numa pasta protegida e limita quem pode aceder ao computador.
- Para manter o código de recuperação visível até à confirmação, a aplicação guarda temporariamente esse código no ficheiro local de credenciais. Qualquer pessoa com acesso a esse ficheiro pode lê-lo; protege a pasta e confirma que guardaste o código para remover a sua cópia visível.
- Antes de usar dados pessoais reais numa instituição, revê os requisitos de privacidade, controlo de acesso, cópias de segurança e recuperação.

## Apresentação institucional

O Livro de Cadastro é uma aplicação de apoio à gestão de registos. Permite centralizar a consulta de nomes e números de processo, importar registos de folhas de cálculo, consultar pesquisas anteriores e criar cópias de segurança. A sua adequação a uma instituição deve ser validada com dados de teste e com os procedimentos de segurança exigidos por essa instituição.

## Autor

Ipboy Cipher
