# Regras Arquiteturais e Diretrizes do Projeto MenuMan

## 1. Tipagem e Documentação
- **Type Hints**: Obrigatório o uso de type hints (PEP 484) em todas as funções, métodos e classes (ex: `def func(name: str) -> bool:`).
- **Docstrings**: Utilizar docstrings no padrão Google para todas as classes e funções principais, explicando o propósito, os argumentos e o retorno.

## 2. Arquitetura
- **Separação de Preocupações (SoC)**:
  - `main.py`: Ponto de entrada. Gerencia o parser de argumentos (`argparse`) para separar o modo UI do modo CLI (`--copy`).
  - `ui.py`: Contém a interface gráfica construída com `customtkinter`. Deve ser agnóstica em relação ao registro do Windows, apenas chamando os controladores.
  - `registry_manager.py`: Módulo responsável pelas operações no `winreg`. Gerencia a adição e remoção do menu em cascata no Registro do Windows.
  - `data_manager.py`: Módulo responsável pelas operações CRUD no arquivo `data.json`.
  - `clipboard_manager.py`: Módulo para gerenciar a cópia para a área de transferência (`pyperclip`) e a notificação (`win11toast`).

## 3. Padrões de Código e Linting
- **Convenções de Nomenclatura**: Seguir a PEP 8. `snake_case` para variáveis e funções, `PascalCase` para classes.
- **Tratamento de Erros**:
  - Falhas de leitura/escrita no JSON devem gerar recriação silenciosa de um JSON vazio ou log de erro.
  - Erros de Registro devem ser capturados e exibidos via MessageBox na UI, não devem quebrar o programa de forma abrupta.
- **Modo CLI (Silencioso)**:
  - Nenhuma janela, terminal ou console extra deve permanecer aberto no modo de cópia.
  - Notificações de sucesso ou erro no modo CLI devem ser exclusivamente visuais (sem som).

## 4. Gerenciamento do Registro (Registry)
- A chave base do aplicativo deve estar localizada em `HKEY_CURRENT_USER\Software\Classes\*\shell` e `HKEY_CURRENT_USER\Software\Classes\Directory\Background\shell` para não exigir elevação de privilégios de administrador (UAC).
- Utilizar a propriedade `MUIVerb` e subchaves internas `shell` para formar a cascata do submenu, garantindo uma atualização instantânea sem reiniciar o `explorer.exe`.

