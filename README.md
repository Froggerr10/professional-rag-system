# 🚀 David's RAG System

Sistema RAG profissional para masterização completa da arte de Retrieval-Augmented Generation.

## 📋 Estrutura do Projeto

```
rag_system/
├── data/
│   ├── raw/          # Seus documentos originais (PDF, DOCX, TXT)
│   ├── processed/    # Documentos processados (JSON)
│   ├── chunks/       # Chunks com diferentes estratégias
│   └── evaluation/   # Datasets de avaliação
├── results/          # Resultados de testes e métricas
├── chroma_db/        # Banco de dados vetorial (criado automaticamente)
├── config.yaml       # Configuração central
├── .env              # Suas chaves de API (criar a partir do .env.example)
└── *.py              # Scripts do sistema
```

## 🏗️ Instalação Rápida

1. **Setup automático:**
   ```bash
   python setup.py
   ```

2. **Configurar API keys:**
   - Copie `.env.example` para `.env`
   - Adicione suas chaves de API (OpenAI, Gemini, etc.)

3. **Testar o sistema:**
   ```bash
   # Processar documentos
   python document_processor.py
   
   # Aplicar estratégias de chunking
   python chunking_engine.py
   ```

## 🎯 Filosofia do Sistema

Este RAG segue a metodologia do vídeo analisado:

1. **Múltiplas estratégias de chunking** - Testa várias abordagens
2. **Avaliação sistemática** - Métricas quantitativas para cada estratégia
3. **Configuração flexível** - Tudo ajustável via YAML
4. **Observabilidade completa** - Tracking de cada decisão do sistema

## 📊 Estratégias Implementadas

### Chunking:
- **Recursive**: Preserva estrutura natural do texto
- **Token-based**: Controle preciso de tokens
- **Semantic**: Divisão baseada em significado

### Retrieval:
- **Standard Similarity**: Busca por similaridade vetorial
- **HyDE Enhanced**: Com documento hipotético
- **Hybrid Search**: Combina diferentes abordagens

## 🔧 Configuração

Edite `config.yaml` para:
- Ajustar estratégias de chunking
- Configurar parâmetros de retrieval
- Escolher modelos LLM
- Definir métricas de avaliação

## 📈 Próximas Funcionalidades

- [ ] Embedding Generator (conversão texto → vetores)
- [ ] RAG Agent (sistema de resposta)
- [ ] Evaluation System (métricas automáticas)
- [ ] Web Interface (dashboard interativo)
- [ ] Advanced RAG (Graph RAG, Multi-modal)

## 🎓 Aprendizado

Cada arquivo é amplamente comentado explicando:
- **Por que** cada decisão foi tomada
- **Como** cada componente funciona
- **Quando** usar cada estratégia

## 🚀 Status Atual

✅ Document Processing
✅ Chunking Engine  
🔄 Embedding Generator (próximo)
⏳ RAG Agent
⏳ Evaluation System

---

**Desenvolvido por David De Cunto**  
*Masterização completa da arte do RAG*