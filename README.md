# Supabase Document Converter API

API REST simples para converter documentos PDF do Supabase Storage para Markdown usando IA.

## 🚀 Deploy no Railway

### Passo a Passo

1. **Criar projeto no Railway**
   - Acesse [railway.app](https://railway.app)
   - Crie um novo projeto
   - Conecte seu repositório GitHub ou faça upload do código

2. **Configurar Variáveis de Ambiente**
   No Railway, vá em **Variables** e adicione todas as variáveis necessárias:
   
   **Obrigatórias:**
   ```
   OPENAI_API_KEY=sk-sua-chave-aqui
   SERVICE_ROLE_KEY_SUPABASE=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
   ```
   
   **Opcionais (com valores padrão):**
   ```
   LLM_MODEL=gpt-4o-mini
   SUPABASE_URL=https://hccolkrnyrxcbxuuajwq.supabase.co/storage/v1
   SUPABASE_API_URL=https://hccolkrnyrxcbxuuajwq.supabase.co/rest/v1
   SUPABASE_BUCKET=supplier-documents
   SUPABASE_PREFIX=6b543c9c-d3a7-4e18-9742-8a9d4a62d7fa/case_study/
   ```
   
   ⚠️ **Nota:** A porta `PORT` é definida automaticamente pelo Railway.

3. **Deploy**
   - Railway detecta automaticamente o `Procfile` e `runtime.txt`
   - O deploy inicia automaticamente após o push
   - A API será executada com Gunicorn (servidor WSGI para produção)
   - A URL da API será fornecida pelo Railway

4. **Verificar Health Check**
   ```bash
   curl https://seu-projeto.railway.app/health
   ```

---

## 💻 Desenvolvimento Local

### 1. Instalar Dependências
```bash
pip install -r requirements.txt
```

### 2. Configurar Ambiente
Crie arquivo `.env`:
```
# Obrigatórias
OPENAI_API_KEY=sk-sua-chave-aqui
SERVICE_ROLE_KEY_SUPABASE=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...

# Opcionais (com valores padrão)
LLM_MODEL=gpt-4o-mini
PORT=5001
SUPABASE_URL=https://hccolkrnyrxcbxuuajwq.supabase.co/storage/v1
SUPABASE_API_URL=https://hccolkrnyrxcbxuuajwq.supabase.co/rest/v1
SUPABASE_BUCKET=supplier-documents
SUPABASE_PREFIX=6b543c9c-d3a7-4e18-9742-8a9d4a62d7fa/case_study/
```

### 3. Iniciar API
```bash
python api_server.py
```

API disponível em: `http://localhost:5001`

---

## Endpoints

### Health Check
```
GET /health
```

### Converter Documento(s)

A API suporta **3 modos de operação**:

#### 1. Documento Único (Compatibilidade)
```json
POST /api/convert
{
  "id": "document-id",  // opcional
  "path": "userId/documentType/file.pdf"
}
```

#### 2. Múltiplos Documentos (Batch)
```json
POST /api/convert
{
  "documents": [
    {"id": "doc1", "path": "user1/type1/file1.pdf"},
    {"id": "doc2", "path": "user1/type2/file2.pdf"}
  ]
}
```

#### 3. Por Filtros (Integração com Supabase RPC)
```json
POST /api/convert
{
  "filters": {
    "user_id": "userId",
    "document_type": "case_study",  // opcional
    "document_ids": ["id1", "id2"]  // opcional
  }
}
```

**📚 Documentação completa:** Veja [API_DOCUMENTATION.md](API_DOCUMENTATION.md)

---

## Uso no n8n

### Configuração do Nó HTTP Request

**Method:** POST  
**URL:** `http://localhost:5001/api/convert`  
**Body (JSON):**
```json
{
  "id": "85c6f1e3-1fff-4a00-b2d3-dd4865137ff7",
  "path": "6b543c9c-d3a7-4e18-9742-8a9d4a62d7fa/case_study/teste.pdf"
}
```

---

## Exemplo cURL

```bash
curl -X POST "http://localhost:5001/api/convert" \
  -H "Content-Type: application/json" \
  -d '{
    "id": "85c6f1e3-1fff-4a00-b2d3-dd4865137ff7",
    "path": "6b543c9c-d3a7-4e18-9742-8a9d4a62d7fa/case_study/teste.pdf"
  }'
```

---

## Configuração

### Variáveis de Ambiente

| Variável | Obrigatória | Padrão | Descrição |
|----------|-------------|--------|-----------|
| `OPENAI_API_KEY` | ✅ Sim | - | Chave da API OpenAI |
| `SERVICE_ROLE_KEY_SUPABASE` | ✅ Sim | - | Service Role Key do Supabase |
| `LLM_MODEL` | ❌ Não | `gpt-4o-mini` | Modelo LLM a ser usado |
| `PORT` | ❌ Não | `5001` | Porta do servidor (Railway define automaticamente) |
| `SUPABASE_URL` | ❌ Não | `https://hccolkrnyrxcbxuuajwq.supabase.co/storage/v1` | URL do Storage do Supabase |
| `SUPABASE_API_URL` | ❌ Não | `https://hccolkrnyrxcbxuuajwq.supabase.co/rest/v1` | URL da API REST do Supabase |
| `SUPABASE_BUCKET` | ❌ Não | `supplier-documents` | Nome do bucket no Supabase |
| `SUPABASE_PREFIX` | ❌ Não | `6b543c9c-d3a7-4e18-9742-8a9d4a62d7fa/case_study/` | Prefixo dos arquivos |

---

## Segurança

⚠️ **IMPORTANTE:** 
- Mantenha este projeto privado
- Nunca commite tokens ou API keys
- Use HTTPS em produção
- Configure firewall adequadamente

---

## Estrutura

```
API-Get-docs/
├── api_server.py          # API principal
├── requirements.txt       # Dependências Python
├── Procfile              # Configuração Railway (Gunicorn)
├── runtime.txt           # Versão do Python
├── .gitignore            # Arquivos ignorados pelo Git
└── README.md             # Este arquivo
```
