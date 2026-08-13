# Diretrizes do MenuMan

## Qualidade

- Use type hints em toda função, método e retorno.
- Documente classes e funções públicas com docstrings objetivas.
- Mantenha compatibilidade com Python 3.10+ e Windows.
- Execute `python -m pytest` e `python -m ruff check .` antes de entregar alterações.

## Arquitetura

- `main.py`: mutex, logging e inicialização não bloqueante.
- `ui.py`: estado e orquestração da interface; não escreve diretamente no disco.
- `models.py`: modelos imutáveis e resultados tipados.
- `data_manager.py`: única API de leitura e CRUD do vault.
- `vault_index.py`: metadados e índice textual em memória.
- `config_manager.py`: vaults, janela e flags de migração.
- `metadata_manager.py`: recentes, favoritos e demais dados descartáveis por vault.
- `json_store.py`: persistência JSON atômica.
- `registry_manager.py`: atalho e limpeza one-shot de Registro.
- `components/`: componentes de interface sem regras de persistência.

## Regras de dados

- Um arquivo `.md` representa um prompt; o nome é o título e o conteúdo é texto cru UTF-8.
- Subpastas podem ter qualquer profundidade e são representadas por caminhos relativos.
- O vault é a fonte de verdade. Nunca grave arquivos auxiliares dentro dele.
- Valide contenção antes de qualquer escrita, movimento ou exclusão.
- Nunca siga symlinks durante o escaneamento.
- Use escrita temporária e `os.replace()` para conteúdo e JSON.
- Preserve conflitos externos; não sobrescreva um arquivo cuja revisão mudou.
- Uma falha de leitura não equivale a conteúdo vazio.

## UI e desempenho

- Tkinter só pode ser atualizado na thread principal.
- I/O de escaneamento e indexação deve ocorrer em workers.
- Não reconstrua a árvore principal ao copiar ou favoritar.
- Mantenha a paleta e os tokens centralizados em `theme.py`.
- Não introduza emojis, gradientes, cores saturadas ou animação decorativa.
- Todo fluxo precisa funcionar por teclado, com foco visível e texto de erro específico.

## Integração Windows

- A manutenção do atalho e do Registro nunca deve impedir a abertura da UI.
- Migrações de Registro precisam ser one-shot e versionadas.
- O MenuMan não cria menus de contexto.
