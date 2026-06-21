# MenuMan

O **MenuMan** é um gerenciador de textos/prompts frequentes para desktop (Windows).
Salve textos que você usa o tempo todo (assinaturas, chaves Pix, respostas padrão,
prompts) e copie-os com um clique numa interface limpa, com busca, pastas e uma
seção de **Recentes**.

Os dados ficam em um **vault** (uma pasta no disco): **cada prompt é um arquivo
`.md`** — o nome do arquivo é o título e o conteúdo é o texto. Cada subpasta do
vault vira uma pasta de prompts. Isso torna o vault totalmente compatível com
editores de Markdown como o Obsidian.

## Tecnologias

- **Python 3.x**
- **CustomTkinter**: Interface gráfica (UI) moderna com tema dark.

## Instalação

1. Clone o repositório ou baixe os arquivos fonte.
2. Certifique-se de ter o Python 3.x instalado.
3. Instale as dependências:
```powershell
pip install -r requirements.txt
```

## Como Usar

Execute o aplicativo:
```powershell
python main.py
```

- **Adicionar / Editar / Excluir**: use o botão **+** e o painel de edição. Cada
  alteração grava direto no arquivo `.md` correspondente dentro do vault.
- **Copiar**: selecione um prompt e clique em **Copiar** (ou `Ctrl+C`). O prompt
  copiado entra na seção **🕘 Recentes**, que lista os últimos 10 prompts copiados,
  do mais recente para o mais antigo.
- **Busca**: `Ctrl+F` para filtrar por título, pasta ou conteúdo.
- **Vault**: troque/abra/crie vaults pelo seletor no topo da barra lateral (`Ctrl+P`).

Na primeira execução, o app cria um atalho **MenuMan.lnk** na área de trabalho.

## Migração do formato antigo

Versões anteriores guardavam vários prompts por arquivo `.md` (formato agregado
`### Título` + bloco de código). Para converter um vault antigo para o novo formato
(um `.md` por prompt), rode:

```powershell
python migrate_vault.py --dry-run   # confere o que será feito
python migrate_vault.py             # aplica no vault ativo
```

Use `--vault "<caminho>"` para apontar um vault específico. A conversão é feita no
lugar (faça backup antes, se desejar).

> **Dica**: Utilize o PyInstaller (`pyinstaller --noconsole --onefile --name "MenuMan" main.py`) para gerar um executável próprio.
