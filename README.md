# Python Projects — Ipboy Cipher

> Pequenos projetos, competências reais. **HACKING THE FUTURE.**

Repositório de projetos e experiências práticas em Python, desde exercícios de lógica até aplicações com interface, persistência de dados e testes automatizados.

## Projetos presentes

| Projeto | Descrição | Estado/documentação |
|---|---|---|
| [Livro de Cadastro](./LIVRO-CADASTRO/) | Aplicação desktop com Tkinter para gerir e pesquisar registos, importar folhas de cálculo, consultar histórico e criar cópias de segurança. Inclui testes de segurança. | Em evolução; consultar o README do projeto. |
| [IP_OS](./IP_OS/) | Projeto de aprendizagem com calculadora, conversor de unidades, jogo de adivinhação, sistema bancário de demonstração e perguntas/respostas simples. | Projeto educativo. |
| [Brincadeiras](./Brincadeiras/) | Pequenos scripts experimentais em Python. | Experiências de aprendizagem. |

## Tecnologias e conceitos

- Python 3
- Interfaces gráficas com Tkinter
- Estruturas de dados e lógica de programação
- Importação de dados e ficheiros JSON
- Testes automatizados com unittest
- Noções de validação, integridade de cópias de segurança e registos de auditoria

## Começar

Clona ou descarrega este repositório e entra na pasta do projeto que pretendes executar. Os requisitos variam por projeto; lê sempre o respetivo README e requirements.txt.

### Livro de Cadastro

A partir da pasta LIVRO-CADASTRO:

    python -m pip install -r requirements.txt
    python cadastro.py

Para executar os testes de segurança, na mesma pasta:

    python -m unittest -v test_security.py

A interface Tkinter pode exigir uma instalação de Python que inclua suporte a Tk. Usa primeiro dados fictícios e testa cópias de segurança e recuperação antes de considerar a aplicação para um contexto institucional.

### IP_OS

Consulta [IP_OS/README.md](./IP_OS/README.md) para conhecer o projeto e o ponto de entrada disponível.

## Princípios do repositório

- Documentar o que existe, sem apresentar funcionalidades planeadas como concluídas.
- Preferir exemplos reproduzíveis e instruções claras.
- Não incluir palavras-passe, chaves API, dados pessoais reais ou ficheiros de produção.
- Atualizar o README de cada projeto quando os requisitos ou funcionalidades mudarem.

## Autor

**Ipboy Cipher** · Angola  
**HACKING THE FUTURE**