# Regras Arquiteturais e Diretrizes do Projeto MenuMan

## 1. Tipagem e Documentação
- **Type Hints**: Obrigatório o uso de type hints (PEP 484) em todas as funções, métodos e classes (ex: `def func(name: str) -> bool:`).
- **Docstrings**: Utilizar docstrings no padrão Google para todas as classes e funções principais, explicando o propósito, os argumentos e o retorno.

## 2. Arquitetura
- **Separação de Preocupações (SoC)**:
  - `main.py`: Ponto de entrada. Garante instância única, faz a limpeza one-shot de entradas legadas do menu de contexto, cria o atalho `.lnk` e abre a UI.
  - `ui.py`: Contém a interface gráfica construída com `customtkinter`. Orquestra estado e CRUD, chamando os controladores; não toca o Registro.
  - `data_manager.py`: Camada de dados no modelo "um prompt por arquivo". Cada `.md` é um prompt (nome do arquivo = título, conteúdo = texto cru); cada subpasta do vault é uma pasta. Expõe `load_items`, `create_item`, `update_item`, `delete_item`.
  - `config_manager.py`: Lista de vaults conhecidos e vault ativo em `%APPDATA%\MenuMan\config.json`.
  - `recents_manager.py`: Histórico dos prompts copiados (mais recente primeiro), em `%APPDATA%\MenuMan\recents.json`.
  - `registry_manager.py`: Apenas cria/atualiza o atalho `.lnk` na área de trabalho e remove (limpeza one-shot) entradas legadas do menu de contexto. Não cria mais menus.
  - `migrate_vault.py`: Script que converte um vault no formato agregado antigo para o novo formato (um `.md` por prompt).

## 3. Padrões de Código e Linting
- **Convenções de Nomenclatura**: Seguir a PEP 8. `snake_case` para variáveis e funções, `PascalCase` para classes.
- **Tratamento de Erros**:
  - Falhas de leitura/escrita de arquivos (`.md`, `config.json`, `recents.json`) devem ser capturadas com fallback silencioso ou log, sem quebrar o programa.
  - Operações no Registro (limpeza/atalho) devem ser tolerantes a falha e nunca abortar a abertura da UI.

## 4. Modelo de Dados (Vault)
- Um **vault** é um diretório. Cada arquivo `.md` representa **um** prompt: o nome do arquivo (sem extensão) é o título e o conteúdo é o texto cru (sem `###` nem bloco de código).
- Cada **subpasta** real do vault é uma "pasta" de prompts; `.md` soltos na raiz são prompts sem pasta.
- Nomes de arquivo são saneados para o Windows (`_sanitize_filename`), com sufixo ` (n)` em caso de colisão.

## 5. Atalho e Registro
- O app cria um atalho `MenuMan.lnk` na área de trabalho que abre a UI.
- A única interação com o Registro é a leitura de `User Shell Folders` (para achar a área de trabalho) e a remoção, na primeira execução desta versão, de entradas legadas do menu de contexto. O MenuMan não cria mais menus de contexto.

