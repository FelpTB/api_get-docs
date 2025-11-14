from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import os
from openai import OpenAI
from markitdown import MarkItDown
from dotenv import load_dotenv
import tempfile
import logging
from typing import List, Dict, Optional
from werkzeug.utils import secure_filename

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables - REFATORADO COMPLETAMENTE
# Método robusto que lê o .env diretamente e define no os.environ
import pathlib
import threading

class Config:
    """Classe para gerenciar configuração de forma thread-safe e robusta"""
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(Config, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._openai_api_key = None
        self._llm_model = "gpt-4o-mini"
        self._port = 5001
        self._env_vars = {}
        self._load_config()
    
    def _load_config(self):
        """Carrega configuração do .env"""
        self._env_vars = self._load_env_file()
        
        # Carregar OPENAI_API_KEY
        self._openai_api_key = self._get_openai_key()
        
        # Carregar outras variáveis
        self._llm_model = (
            self._env_vars.get("LLM_MODEL") or 
            os.getenv("LLM_MODEL") or 
            "gpt-4o-mini"
        )
        
        self._port = int(
            self._env_vars.get("PORT") or 
            os.getenv("PORT") or 
            os.environ.get("PORT", "5001")
        )
        
        # Validar
        self._validate()
    
    def _load_env_file(self):
        """Carrega variáveis do arquivo .env de forma direta e robusta"""
        env_vars = {}
    
        # Encontrar o arquivo .env
        possible_paths = [
            pathlib.Path(__file__).parent / '.env',
            pathlib.Path.cwd() / '.env',
            pathlib.Path('.env').absolute()
        ]
        
        env_path = None
        for path in possible_paths:
            if path.exists():
                env_path = path
                break
        
        if not env_path:
            logger.warning("Arquivo .env não encontrado em nenhum dos locais esperados")
            return env_vars
        
        logger.info(f"Carregando .env de: {env_path}")
        
        # Ler o arquivo .env diretamente
        try:
            with open(env_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    # Remover espaços e quebras de linha
                    line = line.strip()
                    
                    # Ignorar linhas vazias e comentários
                    if not line or line.startswith('#'):
                        continue
                    
                    # Separar chave e valor
                    if '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip()
                        
                        # Remover aspas se existirem
                        if value.startswith('"') and value.endswith('"'):
                            value = value[1:-1]
                        elif value.startswith("'") and value.endswith("'"):
                            value = value[1:-1]
                        
                        # Validar que a chave não está vazia
                        if not key:
                            logger.warning(f"Linha {line_num}: Chave vazia ignorada")
                            continue
                        
                        # Armazenar variável
                        env_vars[key] = value
                        # Definir no os.environ também
                        os.environ[key] = value
                        logger.info(f"Carregada: {key} = {value[:10]}..." if len(value) > 10 else f"Carregada: {key}")
                        
        except Exception as e:
            logger.error(f"Erro ao ler arquivo .env: {e}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
        
        # Log de resumo
        logger.info(f"Total de variáveis carregadas: {len(env_vars)}")
        if "OPENAI_API_KEY" in env_vars:
            logger.info(f"OPENAI_API_KEY carregada: {len(env_vars['OPENAI_API_KEY'])} caracteres")
        else:
            logger.warning("OPENAI_API_KEY NÃO encontrada no .env!")
        
        return env_vars
    
    def _get_openai_key(self):
        """Obtém OPENAI_API_KEY de múltiplas fontes"""
        logger.info("=" * 60)
        logger.info("Tentando carregar OPENAI_API_KEY...")
        
        _openai_key_raw = None
        source = None
        
        # 1. Tentar do env_vars (leitura direta do arquivo)
        if "OPENAI_API_KEY" in self._env_vars:
            _openai_key_raw = self._env_vars["OPENAI_API_KEY"]
            source = "env_vars (leitura direta)"
            logger.info(f"Encontrado em: {source}")
        
        # 2. Tentar do os.getenv
        if not _openai_key_raw:
            _openai_key_raw = os.getenv("OPENAI_API_KEY")
            if _openai_key_raw:
                source = "os.getenv"
                logger.info(f"Encontrado em: {source}")
        
        # 3. Tentar do os.environ
        if not _openai_key_raw:
            _openai_key_raw = os.environ.get("OPENAI_API_KEY")
            if _openai_key_raw:
                source = "os.environ"
                logger.info(f"Encontrado em: {source}")
        
        # Limpar espaços em branco e garantir que não seja None ou vazio
        if _openai_key_raw and isinstance(_openai_key_raw, str):
            key = _openai_key_raw.strip()
            # Verificar se não ficou vazio após strip
            if not key:
                logger.error("OPENAI_API_KEY ficou vazia após strip()!")
                return None
            else:
                logger.info(f"OPENAI_API_KEY processada: {len(key)} caracteres (fonte: {source})")
                return key
        else:
            logger.error("OPENAI_API_KEY não encontrada em nenhuma fonte!")
            return None
    
    def _validate(self):
        """Valida configuração carregada"""
        logger.info("=" * 60)
        logger.info("CARREGAMENTO DE VARIÁVEIS DE AMBIENTE")
        logger.info("=" * 60)
        
        if self._openai_api_key:
            logger.info(f"✓ OPENAI_API_KEY: Carregada com sucesso")
            logger.info(f"  - Tamanho: {len(self._openai_api_key)} caracteres")
            logger.info(f"  - Inicia com: {self._openai_api_key[:15]}...")
            # Garantir que está no os.environ
            os.environ["OPENAI_API_KEY"] = self._openai_api_key
        else:
            logger.error("✗ OPENAI_API_KEY: NÃO FOI CARREGADA!")
            logger.error("  Verifique se o arquivo .env existe e tem o formato correto:")
            logger.error("  OPENAI_API_KEY=sk-...")
        
        logger.info(f"✓ LLM_MODEL: {self._llm_model}")
        logger.info(f"✓ PORT: {self._port}")
        logger.info("=" * 60)
    
    @property
    def openai_api_key(self):
        """Retorna OPENAI_API_KEY (thread-safe)"""
        if not self._openai_api_key:
            # Tentar recarregar se estiver vazia
            logger.warning("OPENAI_API_KEY vazia, tentando recarregar...")
            self._openai_api_key = self._get_openai_key()
        return self._openai_api_key
    
    @property
    def llm_model(self):
        """Retorna LLM_MODEL"""
        return self._llm_model
    
    @property
    def port(self):
        """Retorna PORT"""
        return self._port

def load_env_file():
    """Função de compatibilidade - usa a classe Config"""
    global config
    return config._env_vars

# Inicializar configuração usando a classe Config
config = Config()

# Tentar também com python-dotenv como fallback
try:
    env_path = pathlib.Path(__file__).parent / '.env'
    if env_path.exists():
        load_dotenv(dotenv_path=env_path, override=True)
        # Atualizar config se necessário
        if not config.openai_api_key:
            config._openai_api_key = os.environ.get("OPENAI_API_KEY")
except Exception as e:
    logger.warning(f"Erro ao usar load_dotenv: {e}")

# Variáveis globais para compatibilidade com código existente
OPENAI_API_KEY = config.openai_api_key
LLM_MODEL = config.llm_model
PORT = config.port

# Configuration - Supabase Storage
# Carregar de variáveis de ambiente ou usar valores padrão
# A classe Config já carregou todas as variáveis do .env para os.environ
SUPABASE_URL = os.getenv("SUPABASE_URL", "https://hccolkrnyrxcbxuuajwq.supabase.co/storage/v1")
SUPABASE_API_URL = os.getenv("SUPABASE_API_URL", "https://hccolkrnyrxcbxuuajwq.supabase.co/rest/v1")
BUCKET_NAME = os.getenv("SUPABASE_BUCKET", "supplier-documents")
PREFIX = os.getenv("SUPABASE_PREFIX", "6b543c9c-d3a7-4e18-9742-8a9d4a62d7fa/case_study/")

# Bearer Token do Supabase (Service Role Key ou Anon Key com permissões)
# IMPORTANTE: Use Service Role Key para acesso completo ao Storage
# Suporta ambos os nomes: SERVICE_ROLE_KEY_SUPABASE ou SUPABASE_SERVICE_ROLE_KEY
BEARER_TOKEN = os.getenv("SERVICE_ROLE_KEY_SUPABASE") or os.getenv("SUPABASE_SERVICE_ROLE_KEY")

if not BEARER_TOKEN:
    logger.error("⚠️  ERRO CRÍTICO: Supabase Service Role Key não encontrada!")
    logger.error("   Configure a variável de ambiente SERVICE_ROLE_KEY_SUPABASE ou SUPABASE_SERVICE_ROLE_KEY")
    raise ValueError("SERVICE_ROLE_KEY_SUPABASE or SUPABASE_SERVICE_ROLE_KEY environment variable is required")

# Log para debug (sem expor a chave completa)
logger.info(f"✓ Supabase Service Role Key carregada (tamanho: {len(BEARER_TOKEN)} caracteres)")
logger.info(f"  Inicia com: {BEARER_TOKEN[:20]}...")

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for n8n

headers = {
    "Authorization": f"Bearer {BEARER_TOKEN}",
    "apikey": BEARER_TOKEN,
    "Content-Type": "application/json"
}


def download_file(file_path):
    """Download a file from Supabase Storage by full path"""
    # Supabase Storage API: codificar apenas caracteres especiais, preservando barras
    # Tentar duas abordagens: com encoding de segmentos e sem encoding de barras
    path_segments = file_path.split('/')
    encoded_segments = [requests.utils.quote(segment, safe='') for segment in path_segments]
    encoded_path_v1 = '/'.join(encoded_segments)
    
    # Alternativa: codificar tudo exceto barras
    encoded_path_v2 = requests.utils.quote(file_path, safe='/')
    
    download_headers = {
        "Authorization": f"Bearer {BEARER_TOKEN}",
        "apikey": BEARER_TOKEN
    }
    
    logger.info(f"Downloading file: {file_path}")
    
    # Tentar primeiro com encoding de segmentos
    download_url = f"{SUPABASE_URL}/object/{BUCKET_NAME}/{encoded_path_v1}"
    logger.info(f"Trying URL (method 1): {download_url}")
    
    try:
        response = requests.get(download_url, headers=download_headers, timeout=100)
        
        if response.status_code == 200:
            logger.info(f"Download successful: {len(response.content)} bytes")
            return response.content, None
        
        # Se falhar, tentar método alternativo
        if response.status_code == 400:
            logger.warning(f"Method 1 failed with 400, trying alternative encoding...")
            download_url = f"{SUPABASE_URL}/object/{BUCKET_NAME}/{encoded_path_v2}"
            logger.info(f"Trying URL (method 2): {download_url}")
            response = requests.get(download_url, headers=download_headers, timeout=100)
        
        # Log detalhado em caso de erro
        if response.status_code != 200:
            logger.error(f"Download failed with status {response.status_code}")
            logger.error(f"Response: {response.text[:500]}")
            logger.error(f"URL used: {download_url}")
            logger.error(f"File path: {file_path}")
            logger.error(f"Encoded path (v1): {encoded_path_v1}")
            logger.error(f"Encoded path (v2): {encoded_path_v2}")
        
        response.raise_for_status()
        logger.info(f"Download successful: {len(response.content)} bytes")
        return response.content, None
        
    except requests.exceptions.RequestException as e:
        logger.error(f"Error downloading {file_path}: {e}")
        if hasattr(e, 'response') and e.response is not None:
            logger.error(f"Response status: {e.response.status_code}")
            logger.error(f"Response body: {e.response.text[:500]}")
        return None, str(e)


def convert_to_markdown(pdf_content):
    """Convert a PDF content to Markdown"""
    # Usar a classe Config para garantir acesso thread-safe
    global config
    
    try:
        # Obter a chave da classe Config (thread-safe)
        logger.info("=" * 60)
        logger.info("DEBUG convert_to_markdown: INICIO")
        
        openai_key = config.openai_api_key
        
        logger.info(f"DEBUG: OPENAI_API_KEY da Config = {repr(openai_key) if openai_key else 'None'}")
        logger.info(f"DEBUG: OPENAI_API_KEY tipo = {type(openai_key)}")
        logger.info(f"DEBUG: OPENAI_API_KEY bool = {bool(openai_key)}")
        
        if openai_key:
            logger.info(f"DEBUG: OPENAI_API_KEY length = {len(openai_key)}")
            logger.info(f"[OK] Usando OPENAI_API_KEY da Config (inicia com: {openai_key[:15]}...)")
        else:
            logger.error("=" * 60)
            logger.error("ERRO CRITICO: OPENAI_API_KEY não disponível na Config!")
            logger.error("=" * 60)
            logger.error(f"config.openai_api_key: {repr(openai_key)}")
            logger.error(f"os.environ.get('OPENAI_API_KEY'): {repr(os.environ.get('OPENAI_API_KEY'))}")
            logger.error(f"os.getenv('OPENAI_API_KEY'): {repr(os.getenv('OPENAI_API_KEY'))}")
            logger.error("=" * 60)
            raise ValueError("OPENAI_API_KEY not found in environment")
        
        logger.info(f"Usando OPENAI_API_KEY (tamanho: {len(openai_key)}, inicia com: {openai_key[:15]}...)")
        client = OpenAI(api_key=openai_key)
        md = MarkItDown(llm_client=client, llm_model=config.llm_model)
        
        # Save content to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
            temp_file.write(pdf_content)
            temp_path = temp_file.name
        
        try:
            logger.info(f"Converting PDF file: {temp_path} (size: {len(pdf_content)} bytes)")
            result = md.convert(temp_path)
            
            # Verificar se o resultado tem conteúdo
            text_content = result.text_content if result and hasattr(result, 'text_content') else None
            
            if text_content is None:
                logger.warning("MarkItDown retornou None para text_content")
                text_content = ""
            elif not isinstance(text_content, str):
                logger.warning(f"MarkItDown retornou tipo inesperado: {type(text_content)}")
                text_content = str(text_content) if text_content else ""
            
            logger.info(f"Conversion completed: {len(text_content)} characters")
            
            return text_content, None
        finally:
            # Cleanup temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)
                
    except ValueError as e:
        # Erro específico de chave não encontrada
        logger.error("=" * 60)
        logger.error("ERRO: OPENAI_API_KEY não encontrada!")
        logger.error("=" * 60)
        logger.error(f"Variável global OPENAI_API_KEY: {repr(OPENAI_API_KEY)}")
        logger.error(f"Tipo: {type(OPENAI_API_KEY)}")
        logger.error(f"É None? {OPENAI_API_KEY is None}")
        logger.error(f"É string vazia? {OPENAI_API_KEY == ''}")
        logger.error(f"os.environ.get('OPENAI_API_KEY'): {repr(os.environ.get('OPENAI_API_KEY'))}")
        logger.error(f"os.getenv('OPENAI_API_KEY'): {repr(os.getenv('OPENAI_API_KEY'))}")
        logger.error("=" * 60)
        return None, str(e)
    except Exception as e:
        logger.error(f"Conversion error: {e}")
        logger.error(f"Tipo do erro: {type(e)}")
        import traceback
        logger.error(f"Traceback completo:\n{traceback.format_exc()}")
        return None, str(e)


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "service": "Supabase Document Converter API"
    }), 200


@app.route("/debug/env", methods=["GET"])
def debug_env():
    """Debug endpoint to check environment variables (without exposing values)"""
    global config
    
    # Verificar classe Config
    config_key = config.openai_api_key
    config_key_available = bool(config_key)
    
    # Verificar variável global (compatibilidade)
    global_key = OPENAI_API_KEY
    global_key_available = bool(global_key)
    
    # Verificar os.environ
    env_key = os.environ.get("OPENAI_API_KEY")
    env_key_available = bool(env_key)
    
    return jsonify({
        "config_OPENAI_API_KEY": {
            "available": config_key_available,
            "length": len(config_key) if config_key else 0,
            "starts_with": config_key[:15] + "..." if config_key and len(config_key) > 15 else (config_key if config_key else "None")
        },
        "global_OPENAI_API_KEY": {
            "available": global_key_available,
            "length": len(global_key) if global_key else 0,
            "starts_with": global_key[:15] + "..." if global_key and len(global_key) > 15 else (global_key if global_key else "None")
        },
        "os.environ.get": {
            "available": env_key_available,
            "length": len(env_key) if env_key else 0
        },
        "LLM_MODEL": config.llm_model,
        "PORT": config.port,
        "diagnosis": "OK" if config_key_available else "PROBLEM: Config not loaded"
    }), 200


@app.route("/api/convert", methods=["POST"])
def convert_by_path():
    """Convert document(s) to Markdown
    
    Supports both single and batch conversion:
    
    Single Document:
    {
        "id": "document-id",  // optional
        "path": "full/path/to/document.pdf"
    }
    
    Multiple Documents (Batch):
    {
        "documents": [
            {"id": "doc1", "path": "user1/type1/file1.pdf"},
            {"id": "doc2", "path": "user1/type2/file2.pdf"}
        ]
    }
    
    Filter by Parameters:
    {
        "filters": {
            "user_id": "userId",           // optional: filter by user
            "document_type": "case_study", // optional: filter by type
            "document_ids": ["id1", "id2"] // optional: specific document IDs
        }
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "Request body is required"}), 400
        
        # Check if it's a batch request
        if 'documents' in data:
            return convert_batch(data['documents'])
        
        # Check if it's a filter request
        if 'filters' in data:
            return convert_by_filters(data['filters'])
        
        # Single document (backward compatibility)
        if 'path' not in data:
            return jsonify({"error": "Missing 'path' in request body. Use 'documents' for batch or 'filters' for filtered conversion."}), 400
        
        file_path = data['path']
        doc_id = data.get('id', '')
        
        # Extract file name from path
        file_name = os.path.basename(file_path)
        
        logger.info(f"Converting single document: {file_name} (path: {file_path})")
        
        # Download the file
        content, error = download_file(file_path)
        
        if error:
            return jsonify({"error": f"Download failed: {error}"}), 500
        
        # Convert to Markdown
        markdown, error = convert_to_markdown(content)
        
        if error:
            return jsonify({"error": f"Conversion failed: {error}"}), 500
        
        return jsonify({
            "success": True,
            "id": doc_id,
            "path": file_path,
            "file_name": file_name,
            "markdown": markdown,
            "length": len(markdown)
        }), 200
        
    except Exception as e:
        logger.error(f"Error in convert_by_path: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({"error": str(e)}), 500


def convert_batch(documents):
    """Convert multiple documents in batch"""
    if not documents or not isinstance(documents, list):
        return jsonify({"error": "Invalid 'documents' array"}), 400
    
    if len(documents) == 0:
        return jsonify({"error": "Empty 'documents' array"}), 400
    
    logger.info(f"Processing batch conversion: {len(documents)} documents")
    
    results = []
    errors = []
    
    for idx, doc in enumerate(documents, 1):
        doc_id = doc.get('id', f'doc_{idx}')
        file_path = doc.get('path', '')
        
        if not file_path:
            errors.append({
                "index": idx,
                "id": doc_id,
                "error": "Missing 'path' in document"
            })
            continue
        
        file_name = os.path.basename(file_path)
        logger.info(f"[{idx}/{len(documents)}] Processing: {file_name}")
        
        try:
            # Download
            content, error = download_file(file_path)
            if error:
                errors.append({
                    "index": idx,
                    "id": doc_id,
                    "path": file_path,
                    "error": f"Download failed: {error}"
                })
                continue
            
            # Convert
            markdown, error = convert_to_markdown(content)
            if error:
                errors.append({
                    "index": idx,
                    "id": doc_id,
                    "path": file_path,
                    "error": f"Conversion failed: {error}"
                })
                continue
            
            results.append({
                "id": doc_id,
                "path": file_path,
                "file_name": file_name,
                "markdown": markdown,
                "length": len(markdown),
                "success": True
            })
            
        except Exception as e:
            logger.error(f"Error processing document {idx}: {e}")
            errors.append({
                "index": idx,
                "id": doc_id,
                "path": file_path,
                "error": str(e)
            })
    
    return jsonify({
        "success": len(errors) == 0,
        "total": len(documents),
        "converted": len(results),
        "failed": len(errors),
        "results": results,
        "errors": errors if errors else None
    }), 200 if len(errors) == 0 else 207  # 207 Multi-Status


def get_documents_from_supabase(user_id: Optional[str] = None, 
                                document_type: Optional[str] = None,
                                document_ids: Optional[List[str]] = None) -> List[Dict]:
    """Fetch documents from Supabase using RPC 'listar_documentos_fornecedor'"""
    try:
        rpc_url = f"{SUPABASE_API_URL}/rpc/listar_documentos_fornecedor"
        
        payload = {}
        if user_id:
            payload['p_supplier_id'] = user_id
        
        headers_rpc = {
            "Authorization": f"Bearer {BEARER_TOKEN}",
            "apikey": BEARER_TOKEN,
            "Content-Type": "application/json",
            "Prefer": "return=representation"
        }
        
        logger.info(f"Calling Supabase RPC: listar_documentos_fornecedor with payload: {payload}")
        response = requests.post(rpc_url, json=payload, headers=headers_rpc, timeout=30)
        
        if response.status_code != 200:
            logger.error(f"RPC call failed: {response.status_code} - {response.text}")
            return []
        
        documents = response.json()
        logger.info(f"RPC returned {len(documents)} documents")
        
        # Apply filters
        filtered = []
        for doc in documents:
            # Filter by document_type if provided
            if document_type and doc.get('document_type') != document_type:
                continue
            
            # Filter by document_ids if provided
            if document_ids and doc.get('id') not in document_ids:
                continue
            
            filtered.append({
                'id': doc.get('id'),
                'path': doc.get('file_path'),
                'file_name': doc.get('file_name'),
                'display_name': doc.get('display_name'),
                'document_type': doc.get('document_type')
            })
        
        return filtered
        
    except Exception as e:
        logger.error(f"Error calling Supabase RPC: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return []


def convert_by_filters(filters):
    """Convert documents based on filters using Supabase RPC"""
    user_id = filters.get('user_id')
    document_type = filters.get('document_type')
    document_ids = filters.get('document_ids', [])
    
    logger.info(f"Filter request - user_id: {user_id}, document_type: {document_type}, document_ids: {len(document_ids) if document_ids else 0}")
    
    # Validate required filters
    if not user_id and not document_ids:
        return jsonify({
            "error": "Missing required filter",
            "message": "Either 'user_id' or 'document_ids' must be provided in filters"
        }), 400
    
    # Fetch documents from Supabase
    documents_data = get_documents_from_supabase(
        user_id=user_id,
        document_type=document_type,
        document_ids=document_ids if document_ids else None
    )
    
    if not documents_data:
        return jsonify({
            "success": False,
            "message": "No documents found matching the filters",
            "filters": filters
        }), 404
    
    # Convert to format expected by convert_batch
    documents = [
        {
            'id': doc.get('id', ''),
            'path': doc.get('path', '')
        }
        for doc in documents_data
    ]
    
    logger.info(f"Found {len(documents)} documents to convert")
    
    # Use batch conversion
    return convert_batch(documents)


@app.route("/api/convert/upload", methods=["POST"])
def convert_upload():
    """Convert a local uploaded file to Markdown (for testing)
    
    Accepts multipart/form-data with a 'file' field
    """
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file provided. Use 'file' field in multipart/form-data"}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400
        
        # Read file content
        file_content = file.read()
        
        if not file_content:
            return jsonify({"error": "File is empty"}), 400
        
        logger.info(f"Converting uploaded file: {file.filename} (size: {len(file_content)} bytes)")
        
        # Convert to Markdown
        markdown, error = convert_to_markdown(file_content)
        
        if error:
            return jsonify({"error": f"Conversion failed: {error}"}), 500
        
        return jsonify({
            "success": True,
            "file_name": secure_filename(file.filename),
            "markdown": markdown,
            "length": len(markdown)
        }), 200
        
    except Exception as e:
        logger.error(f"Error in convert_upload: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = config.port
    
    logger.info("=" * 60)
    logger.info("Supabase Document Converter API")
    logger.info("=" * 60)
    logger.info(f"Starting on http://0.0.0.0:{port}")
    logger.info(f"Health check: http://localhost:{port}/health")
    logger.info("=" * 60)
    
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
