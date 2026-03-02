"""
Chunking Engine - O coração da divisão inteligente de texto
David's RAG System - Fase 2: Estratégias de Chunking

Por que múltiplas estratégias?
- Diferentes tipos de conteúdo precisam de abordagens diferentes
- Não existe uma estratégia perfeita para todos os casos
- Testamos várias e escolhemos a melhor para cada situação
"""

import json
import yaml
from pathlib import Path
from typing import List, Dict, Any, Tuple
from langchain.text_splitter import (
    RecursiveCharacterTextSplitter,
    TokenTextSplitter,
    CharacterTextSplitter
)
from langchain.schema import Document
from rich.console import Console
from rich.progress import track
import tiktoken

console = Console()

class ChunkingEngine:
    """
    Engine principal para todas as estratégias de chunking.
    
    Filosofia: Testar múltiplas abordagens e medir qual funciona melhor.
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.chunking_strategies = self.config['chunking_strategies']
        self.encoding = tiktoken.get_encoding("cl100k_base")  # GPT-4 encoding
    
    def count_tokens(self, text: str) -> int:
        """
        Conta tokens usando o encoding do GPT-4.
        Essencial para não estourar limites de contexto.
        """
        return len(self.encoding.encode(text))
    
    def recursive_chunking(self, documents: List[Dict], config: Dict) -> List[Dict]:
        """
        Recursive Character Splitting - A estratégia mais comum.
        
        Por que funciona bem?
        - Tenta preservar parágrafos inteiros
        - Se não couber, divide por frases
        - Se ainda não couber, divide por palavras
        - Último recurso: divide por caracteres
        """
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=config['chunk_size'],
            chunk_overlap=config['chunk_overlap'],
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]  # Ordem de preferência
        )
        
        chunks = []
        
        for doc in documents:
            # Converte para formato LangChain
            langchain_doc = Document(
                page_content=doc['content'],
                metadata=doc['metadata']
            )
            
            # Aplica o splitting
            split_docs = splitter.split_documents([langchain_doc])
            
            # Converte de volta e adiciona metadados de chunking
            for i, split_doc in enumerate(split_docs):
                chunk_metadata = split_doc.metadata.copy()
                chunk_metadata.update({
                    'chunk_index': i,
                    'chunk_strategy': 'recursive',
                    'chunk_size_config': config['chunk_size'],
                    'chunk_overlap_config': config['chunk_overlap'],
                    'chunk_actual_size': len(split_doc.page_content),
                    'chunk_token_count': self.count_tokens(split_doc.page_content)
                })
                
                chunks.append({
                    'content': split_doc.page_content,
                    'metadata': chunk_metadata
                })
        
        return chunks
    
    def token_chunking(self, documents: List[Dict], config: Dict) -> List[Dict]:
        """
        Token-based splitting - Divide baseado em número de tokens.
        
        Quando usar?
        - Quando você precisa controlar exatamente quantos tokens vai usar
        - Para modelos com limites rígidos de contexto
        """
        splitter = TokenTextSplitter(
            chunk_size=config['chunk_size'],
            chunk_overlap=config['chunk_overlap'],
            encoding_name="cl100k_base"  # GPT-4 encoding
        )
        
        chunks = []
        
        for doc in documents:
            langchain_doc = Document(
                page_content=doc['content'],
                metadata=doc['metadata']
            )
            
            split_docs = splitter.split_documents([langchain_doc])
            
            for i, split_doc in enumerate(split_docs):
                chunk_metadata = split_doc.metadata.copy()
                chunk_metadata.update({
                    'chunk_index': i,
                    'chunk_strategy': 'token',
                    'chunk_size_config': config['chunk_size'],
                    'chunk_overlap_config': config['chunk_overlap'],
                    'chunk_actual_tokens': self.count_tokens(split_doc.page_content),
                    'chunk_char_count': len(split_doc.page_content)
                })
                
                chunks.append({
                    'content': split_doc.page_content,
                    'metadata': chunk_metadata
                })
        
        return chunks
    
    def semantic_chunking(self, documents: List[Dict], config: Dict) -> List[Dict]:
        """
        Semantic Chunking - Tenta dividir por significado.
        
        IMPORTANTE: Esta é uma versão simplificada.
        Uma versão completa usaria embeddings para detectar mudanças semânticas.
        
        Por enquanto, usa indicadores textuais (parágrafos, títulos, etc.)
        """
        chunks = []
        
        for doc in documents:
            content = doc['content']
            
            # Divide por paragráfos duplos (indicador comum de mudança de tópico)
            potential_chunks = content.split('\n\n')
            
            current_chunk = ""
            chunk_index = 0
            
            for paragraph in potential_chunks:
                paragraph = paragraph.strip()
                if not paragraph:
                    continue
                
                # Verifica se adicionar este parágrafo ultrapassa o limite
                test_chunk = current_chunk + "\n\n" + paragraph if current_chunk else paragraph
                
                if (len(test_chunk) <= config['max_chunk_size'] and 
                    len(current_chunk) < config['min_chunk_size']):
                    current_chunk = test_chunk
                else:
                    # Salva o chunk atual se não estiver vazio
                    if current_chunk:
                        chunk_metadata = doc['metadata'].copy()
                        chunk_metadata.update({
                            'chunk_index': chunk_index,
                            'chunk_strategy': 'semantic',
                            'chunk_min_size_config': config['min_chunk_size'],
                            'chunk_max_size_config': config['max_chunk_size'],
                            'chunk_actual_size': len(current_chunk),
                            'chunk_token_count': self.count_tokens(current_chunk)
                        })
                        
                        chunks.append({
                            'content': current_chunk,
                            'metadata': chunk_metadata
                        })
                        
                        chunk_index += 1
                    
                    # Inicia novo chunk
                    current_chunk = paragraph
            
            # Não esqueça do último chunk
            if current_chunk:
                chunk_metadata = doc['metadata'].copy()
                chunk_metadata.update({
                    'chunk_index': chunk_index,
                    'chunk_strategy': 'semantic',
                    'chunk_min_size_config': config['min_chunk_size'],
                    'chunk_max_size_config': config['max_chunk_size'],
                    'chunk_actual_size': len(current_chunk),
                    'chunk_token_count': self.count_tokens(current_chunk)
                })
                
                chunks.append({
                    'content': current_chunk,
                    'metadata': chunk_metadata
                })
        
        return chunks
    
    def apply_strategy(self, strategy_name: str, documents: List[Dict]) -> List[Dict]:
        """
        Aplica uma estratégia específica de chunking.
        """
        if strategy_name not in self.chunking_strategies:
            raise ValueError(f"Estratégia {strategy_name} não encontrada na configuração")
        
        config = self.chunking_strategies[strategy_name]
        
        console.print(f"[blue]Aplicando estratégia: {strategy_name}[/blue]")
        console.print(f"[dim]Configuração: {config}[/dim]")
        
        if config['type'] == 'recursive':
            return self.recursive_chunking(documents, config)
        elif config['type'] == 'token':
            return self.token_chunking(documents, config)
        elif config['type'] == 'semantic':
            return self.semantic_chunking(documents, config)
        else:
            raise ValueError(f"Tipo de chunking não suportado: {config['type']}")
    
    def process_all_strategies(self, processed_docs_path: str, output_dir: str) -> Dict[str, Any]:
        """
        Aplica todas as estratégias de chunking configuradas.
        
        Salva cada estratégia em arquivo separado para comparação posterior.
        """
        # Carrega documentos processados
        with open(processed_docs_path, 'r', encoding='utf-8') as f:
            documents = json.load(f)
        
        console.print(f"[blue]Carregados {len(documents)} documentos processados[/blue]")
        
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        results = {}
        
        for strategy_name in track(self.chunking_strategies.keys(), 
                                  description="Aplicando estratégias de chunking..."):
            try:
                chunks = self.apply_strategy(strategy_name, documents)
                
                # Salva chunks desta estratégia
                strategy_file = output_path / f"chunks_{strategy_name}.json"
                with open(strategy_file, 'w', encoding='utf-8') as f:
                    json.dump(chunks, f, ensure_ascii=False, indent=2)
                
                # Coleta estatísticas
                total_tokens = sum(chunk['metadata'].get('chunk_token_count', 0) for chunk in chunks)
                avg_chunk_size = sum(len(chunk['content']) for chunk in chunks) / len(chunks) if chunks else 0
                
                results[strategy_name] = {
                    'chunk_count': len(chunks),
                    'total_tokens': total_tokens,
                    'avg_chunk_size': round(avg_chunk_size, 2),
                    'file_path': str(strategy_file)
                }
                
                console.print(f"[green]✓ {strategy_name}: {len(chunks)} chunks gerados[/green]")
                
            except Exception as e:
                console.print(f"[red]✗ Erro em {strategy_name}: {e}[/red]")
                results[strategy_name] = {'error': str(e)}
        
        # Salva resumo das estatísticas
        summary_file = output_path / "chunking_summary.json"
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        console.print(f"[bold green]✅ Chunking concluído! Resumo em: {summary_file}[/bold green]")
        
        return results

def main():
    """
    Função principal para testar o chunking engine.
    """
    console.print("[bold blue]🔪 RAG Chunking Engine - Iniciando...[/bold blue]")
    
    engine = ChunkingEngine()
    
    # Verifica se existem documentos processados
    processed_file = "./data/processed/processed_documents.json"
    if not Path(processed_file).exists():
        console.print("[red]❌ Documentos processados não encontrados![/red]")
        console.print("[yellow]Execute primeiro: python document_processor.py[/yellow]")
        return
    
    # Aplica todas as estratégias
    results = engine.process_all_strategies(
        processed_docs_path=processed_file,
        output_dir="./data/chunks/"
    )
    
    # Mostra resumo
    console.print("\n[bold blue]📊 Resumo das Estratégias:[/bold blue]")
    for strategy, stats in results.items():
        if 'error' not in stats:
            console.print(f"[green]{strategy}:[/green] {stats['chunk_count']} chunks, "
                         f"~{stats['avg_chunk_size']} chars/chunk")
        else:
            console.print(f"[red]{strategy}:[/red] {stats['error']}")

if __name__ == "__main__":
    main()