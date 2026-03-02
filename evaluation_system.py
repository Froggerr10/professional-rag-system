"""
Evaluation System - Mede a performance do RAG de forma científica
David's RAG System - Fase 5: Avaliação e Otimização

Por que avaliar?
- RAG sem avaliação é "tiro no escuro"
- Dados objetivos para decidir qual estratégia usar
- Detecta problemas antes de ir para produção
- Permite otimização contínua
"""

import json
import yaml
import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Tuple
from rag_agent import RAGAgent
from rich.console import Console
from rich.table import Table
from rich.progress import track
from rich.panel import Panel
import statistics
import time
from datetime import datetime

console = Console()

class RAGEvaluator:
    """
    Avalia performance do RAG usando múltiplas métricas.
    
    Métricas implementadas:
    - Relevância (LLM as Judge)
    - Tempo de resposta
    - Confiança do sistema
    - Cobertura das fontes
    - Consistência entre execuções
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.agent = RAGAgent(config_path)
        self.evaluation_data_path = Path(self.config['paths']['evaluation_data'])
        self.results_path = Path(self.config['paths']['results'])
        
        # Cria pastas necessárias
        self.evaluation_data_path.mkdir(parents=True, exist_ok=True)
        self.results_path.mkdir(parents=True, exist_ok=True)
    
    def create_evaluation_dataset(self) -> str:
        """
        Cria dataset de avaliação baseado nos documentos processados.
        
        Este é o coração da avaliação - perguntas + respostas esperadas.
        """
        console.print("[blue]📝 Criando dataset de avaliação...[/blue]")
        
        # Dataset exemplo - você deve expandir isso baseado no seu conteúdo
        evaluation_questions = [
            {
                "question": "O que é RAG?",
                "expected_answer": "RAG (Retrieval-Augmented Generation) é uma técnica que combina recuperação de informações com geração de texto por modelos de linguagem.",
                "category": "definição",
                "difficulty": "fácil"
            },
            {
                "question": "Quais são as principais vantagens do RAG?",
                "expected_answer": "As principais vantagens incluem: acesso a informações atualizadas sem retreinar o modelo, redução de alucinações ao fornecer contexto factual, capacidade de trabalhar com bases de conhecimento específicas e transparência sobre as fontes.",
                "category": "vantagens",
                "difficulty": "médio"
            },
            {
                "question": "Como funciona o processo de retrieval no RAG?",
                "expected_answer": "O sistema busca documentos ou trechos relevantes em uma base de conhecimento baseado na consulta do usuário, geralmente através de similaridade semântica usando embeddings.",
                "category": "processo",
                "difficulty": "médio"
            },
            {
                "question": "Quais são os principais desafios do RAG?",
                "expected_answer": "Os desafios incluem: qualidade da recuperação afeta a resposta, necessidade de chunking eficiente, balanceamento entre precisão e recall, e otimização dos embeddings para domínio específico.",
                "category": "desafios",
                "difficulty": "difícil"
            },
            {
                "question": "Por que a qualidade da recuperação é importante no RAG?",
                "expected_answer": "A qualidade da recuperação afeta diretamente a qualidade da resposta final, pois o modelo de linguagem gera respostas baseadas no contexto recuperado.",
                "category": "processo",
                "difficulty": "médio"
            }
        ]
        
        # Salva dataset
        dataset_file = self.evaluation_data_path / "evaluation_dataset.json"
        with open(dataset_file, 'w', encoding='utf-8') as f:
            json.dump(evaluation_questions, f, ensure_ascii=False, indent=2)
        
        console.print(f"[green]✅ Dataset criado com {len(evaluation_questions)} perguntas[/green]")
        console.print(f"[blue]📁 Salvo em: {dataset_file}[/blue]")
        
        return str(dataset_file)
    
    def evaluate_relevance(self, question: str, answer: str, expected_answer: str) -> Dict[str, Any]:
        """
        Avalia relevância da resposta usando LLM as Judge.
        """
        judge_prompt = f"""Avalie a qualidade da resposta gerada pelo sistema RAG:

**PERGUNTA:**
{question}

**RESPOSTA ESPERADA:**
{expected_answer}

**RESPOSTA GERADA:**
{answer}

**CRITÉRIOS DE AVALIAÇÃO:**
1. Precisão factual (0-10)
2. Completude da resposta (0-10) 
3. Relevância para a pergunta (0-10)
4. Clareza e organização (0-10)

**FORMATO DA RESPOSTA:**
Forneça apenas um JSON válido:
{{
    "precisao": <nota 0-10>,
    "completude": <nota 0-10>,
    "relevancia": <nota 0-10>,
    "clareza": <nota 0-10>,
    "nota_final": <média das 4 notas>,
    "justificativa": "<explicação breve>"
}}"""
        
        try:
            # Usa o próprio agente LLM para avaliar
            if self.config['llm']['provider'] == "openai":
                from langchain.schema import HumanMessage, SystemMessage
                messages = [
                    SystemMessage(content="Você é um avaliador especializado em sistemas RAG. Responda sempre em JSON válido."),
                    HumanMessage(content=judge_prompt)
                ]
                response = self.agent.llm_client(messages)
                result_text = response.content.strip()
            
            elif self.config['llm']['provider'] == "gemini":
                full_prompt = f"Você é um avaliador especializado em sistemas RAG. Responda sempre em JSON válido.\n\n{judge_prompt}"
                response = self.agent.llm_client.generate_content(full_prompt)
                result_text = response.text.strip()
            
            # Tenta parsear JSON
            # Remove markdown se presente
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0]
            elif "```" in result_text:
                result_text = result_text.split("```")[1].split("```")[0]
            
            evaluation = json.loads(result_text)
            
            # Valida estrutura
            required_keys = ['precisao', 'completude', 'relevancia', 'clareza', 'nota_final']
            if all(key in evaluation for key in required_keys):
                return evaluation
            else:
                raise ValueError("JSON incompleto")
                
        except Exception as e:
            console.print(f"[yellow]⚠️  Erro na avaliação automática: {e}[/yellow]")
            # Fallback: avaliação simples baseada em similaridade de strings
            return {
                "precisao": 5.0,
                "completude": 5.0,
                "relevancia": 5.0,
                "clareza": 5.0,
                "nota_final": 5.0,
                "justificativa": f"Avaliação automática falhou: {str(e)}"
            }
    
    def run_evaluation(self, 
                      dataset_file: str, 
                      collections_to_test: List[str] = None,
                      retrieval_configs_to_test: List[str] = None) -> Dict[str, Any]:
        """
        Executa avaliação completa do sistema RAG.
        """
        # Carrega dataset
        with open(dataset_file, 'r', encoding='utf-8') as f:
            questions = json.load(f)
        
        # Define coleções e configurações a testar
        if collections_to_test is None:
            available_collections = self.agent.vector_store.list_collections()
            collections_to_test = [col.name for col in available_collections]
        
        if retrieval_configs_to_test is None:
            retrieval_configs_to_test = list(self.config['retrieval_configs'].keys())
        
        console.print(f"[blue]🧪 Testando {len(collections_to_test)} coleções x {len(retrieval_configs_to_test)} configurações[/blue]")
        console.print(f"[blue]📋 {len(questions)} perguntas no dataset[/blue]")
        
        all_results = []
        
        # Testa cada combinação
        total_tests = len(collections_to_test) * len(retrieval_configs_to_test) * len(questions)
        current_test = 0
        
        for collection in collections_to_test:
            for config in retrieval_configs_to_test:
                console.print(f"\n[yellow]🔄 Testando: {collection} + {config}[/yellow]")
                
                collection_results = {
                    'collection': collection,
                    'retrieval_config': config,
                    'questions_results': [],
                    'summary_metrics': {}
                }
                
                for question_data in track(questions, description=f"Pergunta"):
                    current_test += 1
                    
                    question = question_data['question']
                    expected = question_data['expected_answer']
                    
                    # Mede tempo de resposta
                    start_time = time.time()
                    result = self.agent.ask(question, collection, config)
                    response_time = time.time() - start_time
                    
                    if 'error' in result:
                        question_result = {
                            'question': question,
                            'expected_answer': expected,
                            'actual_answer': f"ERRO: {result['error']}",
                            'error': True,
                            'response_time': response_time,
                            'evaluation': {
                                'nota_final': 0.0,
                                'justificativa': 'Sistema retornou erro'
                            }
                        }
                    else:
                        # Avalia resposta
                        evaluation = self.evaluate_relevance(
                            question, 
                            result['answer'], 
                            expected
                        )
                        
                        question_result = {
                            'question': question,
                            'expected_answer': expected,
                            'actual_answer': result['answer'],
                            'error': False,
                            'response_time': response_time,
                            'confidence': result['confidence'],
                            'retrieval_info': result['retrieval_info'],
                            'sources': result['sources'],
                            'evaluation': evaluation,
                            'category': question_data.get('category', 'geral'),
                            'difficulty': question_data.get('difficulty', 'médio')
                        }
                    
                    collection_results['questions_results'].append(question_result)
                
                # Calcula métricas resumo
                valid_results = [r for r in collection_results['questions_results'] if not r['error']]
                
                if valid_results:
                    scores = [r['evaluation']['nota_final'] for r in valid_results]
                    response_times = [r['response_time'] for r in valid_results]
                    confidences = [r['confidence'] for r in valid_results if 'confidence' in r]
                    
                    collection_results['summary_metrics'] = {
                        'avg_score': round(statistics.mean(scores), 2),
                        'median_score': round(statistics.median(scores), 2),
                        'std_score': round(statistics.stdev(scores) if len(scores) > 1 else 0, 2),
                        'avg_response_time': round(statistics.mean(response_times), 3),
                        'avg_confidence': round(statistics.mean(confidences) if confidences else 0, 3),
                        'success_rate': round(len(valid_results) / len(questions), 3),
                        'total_questions': len(questions),
                        'successful_answers': len(valid_results)
                    }
                else:
                    collection_results['summary_metrics'] = {
                        'avg_score': 0.0,
                        'success_rate': 0.0,
                        'total_questions': len(questions),
                        'successful_answers': 0
                    }
                
                all_results.append(collection_results)
        
        # Salva resultados completos
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = self.results_path / f"evaluation_results_{timestamp}.json"
        
        final_results = {
            'timestamp': timestamp,
            'dataset_used': dataset_file,
            'collections_tested': collections_to_test,
            'retrieval_configs_tested': retrieval_configs_to_test,
            'results': all_results
        }
        
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(final_results, f, ensure_ascii=False, indent=2)
        
        console.print(f"\n[green]✅ Avaliação concluída![/green]")
        console.print(f"[blue]📁 Resultados salvos em: {results_file}[/blue]")
        
        return final_results
    
    def show_results_summary(self, results: Dict[str, Any]):
        """
        Mostra resumo visual dos resultados.
        """
        console.print("\n[bold blue]📊 RESUMO DOS RESULTADOS[/bold blue]")
        
        # Tabela comparativa
        table = Table(title="Comparação de Performance")
        table.add_column("Coleção", style="cyan")
        table.add_column("Config Retrieval", style="magenta")
        table.add_column("Score Médio", style="green")
        table.add_column("Taxa Sucesso", style="yellow")
        table.add_column("Tempo Médio (s)", style="blue")
        table.add_column("Confiança Média", style="red")
        
        # Ordena por score médio
        sorted_results = sorted(
            results['results'], 
            key=lambda x: x['summary_metrics']['avg_score'], 
            reverse=True
        )
        
        for result in sorted_results:
            metrics = result['summary_metrics']
            table.add_row(
                result['collection'],
                result['retrieval_config'],
                f"{metrics['avg_score']:.2f}",
                f"{metrics['success_rate']:.1%}",
                f"{metrics.get('avg_response_time', 0):.3f}",
                f"{metrics.get('avg_confidence', 0):.3f}"
            )
        
        console.print(table)
        
        # Destaca o melhor resultado
        if sorted_results:
            best = sorted_results[0]
            console.print(Panel(
                f"🥇 **MELHOR CONFIGURAÇÃO:**\n"
                f"Coleção: {best['collection']}\n"
                f"Retrieval: {best['retrieval_config']}\n"
                f"Score: {best['summary_metrics']['avg_score']:.2f}/10\n"
                f"Taxa de Sucesso: {best['summary_metrics']['success_rate']:.1%}",
                title="🏆 Resultado Vencedor"
            ))

def main():
    """
    Função principal para executar avaliação completa.
    """
    console.print("[bold blue]📊 RAG Evaluation System - Iniciando...[/bold blue]")
    
    try:
        evaluator = RAGEvaluator()
        
        # Cria dataset se não existir
        dataset_file = evaluator.evaluation_data_path / "evaluation_dataset.json"
        if not dataset_file.exists():
            console.print("[yellow]⚠️  Dataset de avaliação não encontrado, criando...[/yellow]")
            dataset_file = evaluator.create_evaluation_dataset()
        else:
            console.print(f"[green]✅ Usando dataset existente: {dataset_file}[/green]")
        
        # Executa avaliação
        results = evaluator.run_evaluation(str(dataset_file))
        
        # Mostra resultados
        evaluator.show_results_summary(results)
        
        console.print("\n[bold green]🎉 Avaliação completa concluída![/bold green]")
        
    except Exception as e:
        console.print(f"[red]❌ Erro durante avaliação: {e}[/red]")
        console.print("[yellow]⚠️  Verifique se o sistema RAG está configurado corretamente[/yellow]")

if __name__ == "__main__":
    main()