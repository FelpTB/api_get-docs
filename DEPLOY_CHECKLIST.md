# ✅ Checklist de Deploy no Railway

## Pré-requisitos

- [x] **Segurança**: Token hardcoded removido do código
- [x] **Gunicorn**: Adicionado ao requirements.txt e configurado no Procfile
- [x] **Runtime**: Versão do Python especificada em runtime.txt
- [x] **Documentação**: README atualizado com todas as variáveis de ambiente

## Arquivos de Configuração

- [x] `Procfile` - Configurado com Gunicorn
- [x] `requirements.txt` - Inclui Gunicorn
- [x] `runtime.txt` - Python 3.11.9
- [x] `railway.json` - Configuração opcional do Railway
- [x] `.gitignore` - Configurado corretamente

## Variáveis de Ambiente Obrigatórias no Railway

Configure estas variáveis no painel do Railway:

1. ✅ `OPENAI_API_KEY` - Chave da API OpenAI
2. ✅ `SERVICE_ROLE_KEY_SUPABASE` - Service Role Key do Supabase

## Variáveis de Ambiente Opcionais

Estas têm valores padrão, mas podem ser configuradas se necessário:

- `LLM_MODEL` (padrão: `gpt-4o-mini`)
- `SUPABASE_URL` (padrão: `https://hccolkrnyrxcbxuuajwq.supabase.co/storage/v1`)
- `SUPABASE_API_URL` (padrão: `https://hccolkrnyrxcbxuuajwq.supabase.co/rest/v1`)
- `SUPABASE_BUCKET` (padrão: `supplier-documents`)
- `SUPABASE_PREFIX` (padrão: `6b543c9c-d3a7-4e18-9742-8a9d4a62d7fa/case_study/`)
- `PORT` (definido automaticamente pelo Railway)

## Passos para Deploy

1. **Conectar repositório ao Railway**
   - Acesse [railway.app](https://railway.app)
   - Crie um novo projeto
   - Conecte seu repositório GitHub

2. **Configurar variáveis de ambiente**
   - Vá em **Variables** no painel do Railway
   - Adicione `OPENAI_API_KEY` e `SERVICE_ROLE_KEY_SUPABASE`

3. **Deploy automático**
   - O Railway detectará automaticamente o `Procfile` e `runtime.txt`
   - O deploy iniciará automaticamente

4. **Verificar deploy**
   ```bash
   curl https://seu-projeto.railway.app/health
   ```
   Deve retornar:
   ```json
   {
     "status": "healthy",
     "service": "Supabase Document Converter API"
   }
   ```

## Melhorias Implementadas

1. ✅ **Segurança**: Removido token hardcoded do Supabase
2. ✅ **Produção**: Gunicorn configurado para servidor WSGI robusto
3. ✅ **Configuração**: Runtime do Python especificado
4. ✅ **Documentação**: README completo com todas as variáveis
5. ✅ **Validação**: Erro claro se variáveis obrigatórias estiverem faltando

## Troubleshooting

### Erro: "SERVICE_ROLE_KEY_SUPABASE environment variable is required"
- **Solução**: Configure a variável `SERVICE_ROLE_KEY_SUPABASE` no painel do Railway

### Erro: "OPENAI_API_KEY not found"
- **Solução**: Configure a variável `OPENAI_API_KEY` no painel do Railway

### Erro de timeout
- **Solução**: O timeout está configurado para 300 segundos no Gunicorn. Se necessário, ajuste no Procfile.

### Health check falha
- Verifique os logs do Railway para ver erros de inicialização
- Confirme que todas as variáveis obrigatórias estão configuradas

