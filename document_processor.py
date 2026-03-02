"""
Document Processor - Extrai texto de diferentes formatos
David's RAG System - Fase 1: ETL dos Documentos
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Any
import PyPDF2
from docx import Document
from rich.console import Console
from rich.progress import track

console = Console()

class DocumentProcessor:
    """
    Processa documentos de diferentes formatos e extrai texto limpo.
    
    Por que esta classe?
    - Diferentes formatos precisam de tratamento específico
    - Mantemos metadados importantes (origem, página, etc.)
    - Processamento batch eficiente
    """
    
    def __init__(self, raw_path: str, processed_path: str):
        self.raw_path = Path(raw_path)
        self.processed_path = Path(processed_path)
        self.processed_path.mkdir(parents=True, exist_ok=True)
        
    def process_pdf(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Extrai texto de PDF página por página.
        
        Por que página por página?
        - Preserva estrutura do documento
        - Permite chunking mais inteligente depois
        - Facilita debugging (sabemos de onde veio cada chunk)
        """
        documents = []
        
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num, page in enumerate(pdf_reader.pages):
                    text = page.extract_text().strip()
                    
                    if text:  # Só adiciona páginas com conteúdo
                        documents.append({
                            'content': text,
                            'metadata': {
                                'source': str(file_path.name),
                                'source_type': 'pdf',
                                'page': page_num + 1,
                                'total_pages': len(pdf_reader.pages)
                            }
                        })
                        
        except Exception as e:
            console.print(f"[red]Erro processando {file_path}: {e}[/red]")
            
        return documents
    
    def process_docx(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Extrai texto de arquivos Word.
        Agrupa parágrafos mas mantém estrutura.
        """
        documents = []
        
        try:
            doc = Document(file_path)
            paragraphs = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            
            if paragraphs:
                # Junta parágrafos relacionados em chunks maiores
                content = '\n\n'.join(paragraphs)
                
                documents.append({
                    'content': content,
                    'metadata': {
                        'source': str(file_path.name),
                        'source_type': 'docx',
                        'paragraph_count': len(paragraphs)
                    }
                })
                
        except Exception as e:
            console.print(f"[red]Erro processando {file_path}: {e}[/red]")
            
        return documents
    
    def process_txt(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Processa arquivos de texto simples.
        """
        documents = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read().strip()
                
                if content:
                    documents.append({
                        'content': content,
                        'metadata': {
                            'source': str(file_path.name),
                            'source_type': 'txt',
                            'char_count': len(content)
                        }
                    })
                    
        except Exception as e:
            console.print(f"[red]Erro processando {file_path}: {e}[/red]")
            
        return documents
    
    def process_all_documents(self) -> Dict[str, int]:
        """
        Processa todos os documentos da pasta raw.
        
        Retorna estatísticas do processamento.
        """
        all_documents = []
        stats = {'pdf': 0, 'docx': 0, 'txt': 0, 'errors': 0}
        
        # Mapeia extensões para métodos
        processors = {
            '.pdf': self.process_pdf,
            '.docx': self.process_docx,
            '.txt': self.process_txt
        }
        
        # Encontra todos os arquivos suportados
        supported_files = []
        for ext in processors.keys():
            supported_files.extend(self.raw_path.glob(f"*{ext}"))
        
        console.print(f"[blue]Processando {len(supported_files)} arquivos...[/blue]")
        
        for file_path in track(supported_files, description="Processando documentos..."):
            ext = file_path.suffix.lower()
            
            if ext in processors:
                documents = processors[ext](file_path)
                all_documents.extend(documents)
                stats[ext[1:]] += len(documents)  # Remove o ponto da extensão
            else:
                stats['errors'] += 1
                console.print(f"[yellow]Formato não suportado: {file_path}[/yellow]")
        
        # Salva todos os documentos processados
        output_file = self.processed_path / 'processed_documents.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(all_documents, f, ensure_ascii=False, indent=2)
        
        console.print(f"[green]✓ {len(all_documents)} documentos processados![/green]")
        console.print(f"[blue]Estatísticas: {stats}[/blue]")
        console.print(f"[blue]Arquivo salvo: {output_file}[/blue]")
        
        return stats

def main():
    """
    Função principal para testar o processador.
    """
    console.print("[bold blue]🚀 RAG Document Processor - Iniciando...[/bold blue]")
    
    # Configuração básica
    processor = DocumentProcessor(
        raw_path="./data/raw/",
        processed_path="./data/processed/"
    )
    
    # Cria pasta de exemplo se não existir
    raw_path = Path("./data/raw/")
    raw_path.mkdir(parents=True, exist_ok=True)
    
    # Processa documentos
    stats = processor.process_all_documents()
    
    if sum(stats.values()) == 0:
        console.print("[yellow]⚠️  Nenhum documento encontrado em ./data/raw/[/yellow]")
        console.print("[yellow]Adicione alguns arquivos PDF, DOCX ou TXT e rode novamente![/yellow]")
    
    console.print("[bold green]✅ Processamento concluído![/bold green]")

if __name__ == "__main__":
    main()