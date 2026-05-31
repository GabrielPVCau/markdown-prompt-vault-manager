# MenuMan

O **MenuMan** é um utilitário desktop focado no Windows que adiciona um gerenciador de textos rápidos diretamente no menu de contexto (botão direito) do sistema operacional. Com ele, você pode salvar textos frequentes (como assinaturas, chaves Pix ou respostas padrão) e copiá-los de forma instantânea e 100% invisível em qualquer pasta ou arquivo.

O aplicativo utiliza a arquitetura nativa de Registro do Windows (`HKCU`) para criar menus em cascata perfeitamente integrados ao sistema sem precisar pedir privilégios de Administrador. Todas as notificações ocorrem silenciosamente no canto da tela sem perturbar a navegação.

## Tecnologias

- **Python 3.x**
- **CustomTkinter**: Interface gráfica (UI) moderna com temas do sistema.
- **winreg**: Gerenciador nativo de Registro do Windows para a criação dos submenus.
- **win11toast**: Sistema de notificações assíncronas do Windows.
- **pyperclip**: Motor de cópia para a área de transferência.

## Instalação

1. Clone o repositório ou baixe os arquivos fonte.
2. Certifique-se de ter o Python 3.x instalado.
3. Instale as bibliotecas necessárias através do comando:
```powershell
pip install -r requirements.txt
```

## Como Usar

### Configurando o Menu (UI)
Execute o arquivo principal para abrir a Interface de Gerenciamento:
```powershell
python main.py
```
Nessa tela você pode Adicionar, Editar ou Excluir os títulos e textos que deseja. Sempre que uma mudança for feita na tela, o Registro do Windows será atualizado automaticamente em background.

### Copiando um Texto
1. Clique com o botão direito em sua Área de Trabalho, em qualquer pasta ou arquivo.
2. Posicione o mouse sobre o menu **MenuMan**.
3. Selecione a opção que você cadastrou. O texto será copiado automaticamente para sua Área de Transferência e um pequeno Toast de confirmação silencioso será exibido.

> **Dica**: Utilize o PyInstaller (`pyinstaller --noconsole --onefile --name "MenuMan" main.py`) para gerar um executável próprio e eliminar o console inteiramente ao abrir a UI ou usar o contexto.
