"""
Web Interface Setup - David's RAG System
Instala dependências e inicia a interface web
"""

import subprocess
import sys
from pathlib import Path
from rich.console import Console

console = Console()

def install_streamlit_dependencies():
    """Instala dependências do Streamlit"""
    console.print("[blue]📦 Instalando dependências da interface web...[/blue]")
    
    try:
        # Instala dependências específicas do Streamlit
        result = subprocess.run([
            sys.executable, "-m", "pip", "install", 
            "streamlit>=1.28.0",
            "plotly>=5.17.0"
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            console.print("[green]✅ Dependências instaladas com sucesso![/green]")
            return True
        else:
            console.print(f"[red]❌ Erro na instalação: {result.stderr}[/red]")
            return False
    except Exception as e:
        console.print(f"[red]❌ Erro: {e}[/red]")
        return False

def start_web_interface():
    """Inicia a interface web Streamlit"""
    console.print("[blue]🚀 Iniciando interface web...[/blue]")
    console.print("[yellow]💡 A interface será aberta em: http://localhost:8501[/yellow]")
    console.print("[yellow]💡 Pressione Ctrl+C para parar o servidor[/yellow]")
    
    try:
        # Inicia o Streamlit
        subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py"])
    except KeyboardInterrupt:
        console.print("\n[blue]👋 Interface web encerrada![/blue]")
    except Exception as e:
        console.print(f"[red]❌ Erro iniciando interface: {e}[/red]")

def main():
    """Função principal"""
    console.print("[bold blue]🌐 Web Interface Setup - David's RAG System[/bold blue]")
    
    # Verifica se o app.py existe
    if not Path("app.py").exists():
        console.print("[red]❌ Arquivo app.py não encontrado![/red]")
        console.print("[yellow]Certifique-se de estar no diretório correto do RAG system[/yellow]")
        return
    
    # Instala dependências
    if install_streamlit_dependencies():
        # Inicia interface
        start_web_interface()
    else:
        console.print("[red]❌ Falha na instalação. Interface não pode ser iniciada.[/red]")

if __name__ == "__main__":
    main()