from flask import Flask, request, jsonify, render_template_string
from openai import OpenAI
import os
from twilio.rest import Client
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

# ==================== CONFIGS - USE ENVIRONMENT VARIABLES ====================
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
TWILIO_SID = os.environ.get("TWILIO_SID")
TWILIO_TOKEN = os.environ.get("TWILIO_TOKEN")
SEU_WHATSAPP = os.environ.get("SEU_WHATSAPP")
TWILIO_WHATSAPP_NUMBER = os.environ.get("TWILIO_WHATSAPP_NUMBER")  # Your actual Twilio WhatsApp number
SEU_SITE_LINK = os.environ.get("SEU_SITE_LINK", "https://seusite.com")
# ==============================================================================

# Validate required environment variables
if not all([OPENAI_API_KEY, TWILIO_SID, TWILIO_TOKEN, SEU_WHATSAPP, TWILIO_WHATSAPP_NUMBER]):
    logging.warning("Missing required environment variables")

openai_client = OpenAI(api_key=OPENAI_API_KEY)
twilio_client = Client(TWILIO_SID, TWILIO_TOKEN)

HTML = '''
<!DOCTYPE html>
<html lang="pt-br">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width">
    <title>🤖 ROBO VENDAS</title>
    <style>
        *{margin:0;padding:0;box-sizing:border-box}
        body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);color:#333;padding:20px;min-height:100vh}
        .card{background:white;border-radius:20px;padding:30px;margin:20px 0;box-shadow:0 20px 40px rgba(0,0,0,0.1)}
        input,button{width:100%;padding:20px;margin:15px 0;font-size:18px;border-radius:15px;border:none;box-shadow:0 5px 15px rgba(0,0,0,0.1)}
        button{background:linear-gradient(45deg,#ff6b6b,#ee5a52);color:white;font-weight:bold;font-size:20px;cursor:pointer;transition:all 0.3s}
        button:hover{transform:translateY(-3px);box-shadow:0 10px 25px rgba(255,107,107,0.4)}
        .anuncio{background:#f8f9fa;border-left:5px solid #667eea;padding:20px;margin:15px 0;border-radius:10px}
        .copiar{background:#10b981;color:white;padding:10px;border-radius:8px;cursor:pointer;font-size:14px}
        #status{padding:20px;border-radius:15px;margin:20px 0;font-weight:bold;text-align:center}
        .sucesso{background:#d4edda;color:#155724;border:1px solid #c3e6cb}
        .carregando{background:#fff3cd;color:#856404}
        .erro{background:#f8d7da;color:#721c24;border:1px solid #f5c6cb}
        h1{text-align:center;margin-bottom:10px;font-size:2.5em}
        .rodape{text-align:center;padding:20px;color:#666;font-size:14px}
    </style>
</head>
<body>
    <h1>🤖 ROBO DE VENDAS AUTOMÁTICO</h1>
    
    <div class="card">
        <input id="siteUrl" placeholder="https://meusite.com - Cole aqui!" type="url">
        <button onclick="gerarAnuncios()">🚀 GERAR 5 ANÚNCIOS DIFERENTES</button>
        <div id="status" class="carregando">Cole o link do seu site e clique gerar!</div>
        <div id="anuncios"></div>
    </div>
    
    <div class="card">
        <h3>📱 CHATS (Chegam no WhatsApp)</h3>
        <div id="chatLog">Aguardando mensagens das redes sociais...</div>
    </div>
    
    <div class="rodape">
        <p>✅ Funciona 24h - Responde automático com seu link!</p>
    </div>

    <script>
        async function gerarAnuncios() {
            const url = document.getElementById('siteUrl').value;
            if(!url) return alert('Cole o link do site!');
            
            const status = document.getElementById('status');
            status.textContent = '🎯 Analisando seu site...';
            status.className = 'carregando';
            
            try {
                const response = await fetch('/api/anuncios', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({url: url})
                });
                
                if (!response.ok) {
                    throw new Error('Erro ao gerar anúncios');
                }
                
                const anuncios = await response.json();
                document.getElementById('anuncios').innerHTML = 
                    anuncios.map((anuncio, i) => 
                        `<div class="anuncio">
                            <strong>Anúncio ${i+1}:</strong><br>${anuncio}
                            <br><br><div class="copiar" onclick="copiar('${anuncio.replace(/'/g,"\\'")}')">📋 COPIAR</div>
                        </div>`
                    ).join('');
                
                status.textContent = '✅ PRONTO! Copie e poste nas redes!';
                status.className = 'sucesso';
                
            } catch(e) {
                status.textContent = '❌ Erro! Verifique a chave OpenAI e a URL';
                status.className = 'erro';
                console.error(e);
            }
        }
        
        function copiar(texto) {
            navigator.clipboard.writeText(texto);
            document.getElementById('status').textContent = '📋 Copiado!';
            document.getElementById('status').className = 'sucesso';
        }
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/api/anuncios', methods=['POST'])
def criar_anuncios():
    """Generate 5 different social media ads using OpenAI"""
    try:
        data = request.json
        url = data.get('url', '').strip()
        
        # Validate URL
        if not url:
            return jsonify({'error': 'URL is required'}), 400
        
        if not url.startswith(('http://', 'https://')):
            return jsonify({'error': 'Invalid URL format'}), 400
        
        estilos = ['URGENTE 🔥', 'BENEFÍCIO ✨', 'CURIOSIDADE 😱', 'OFERTA LIMITADA 💥', 'CONVERSACIONAL 💬']
        anuncios = []
        
        for estilo in estilos:
            prompt = f"""Crie ANÚNCIO {estilo} para redes sociais:
            - Máximo 140 caracteres
            - Tom HUMANO e CONVERSACIONAL
            - Emojis variados
            - Call to action FORTE
            - Link: {url}
            """
            
            try:
                response = openai_client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=100,
                    temperature=0.9
                )
                anuncios.append(response.choices[0].message.content.strip())
            except Exception as e:
                logging.error(f"OpenAI error for style {estilo}: {e}")
                anuncios.append(f"🔥 {estilo} Corre ver: {url}")
        
        return jsonify(anuncios)
    
    except Exception as e:
        logging.error(f"Error in criar_anuncios: {e}")
        return jsonify({'error': 'Failed to generate ads'}), 500

@app.route('/api/chat', methods=['POST'])
def webhook_chat():
    """Handle incoming chat messages and send WhatsApp notification"""
    try:
        data = request.json
        
        # Validate input
        rede = data.get('rede', 'Desconhecida').strip()
        usuario = data.get('usuario', 'Cliente').strip()
        mensagem = data.get('mensagem', '').strip()
        
        if not mensagem:
            return jsonify({'status': 'error', 'message': 'Message is required'}), 400
        
        # Prepare WhatsApp notification
        notificacao = f"""🚨 NOVA MENSAGEM!
📱 Rede: {rede}
👤 Cliente: {usuario}
💬 "{mensagem[:100]}..."

🔗 MEU TRABALHO: {SEU_SITE_LINK}"""
        
        # Send WhatsApp notification
        try:
            twilio_client.messages.create(
                body=notificacao,
                from_=TWILIO_WHATSAPP_NUMBER,
                to=SEU_WHATSAPP
            )
            whatsapp_enviado = True
        except Exception as e:
            logging.error(f"Twilio WhatsApp error: {e}")
            whatsapp_enviado = False
        
        # Prepare automatic response
        resposta = f"Olá {usuario}! 😊 Obrigado pelo interesse!\n\nVeja meu trabalho completo:\n{SEU_SITE_LINK}\n\nQualquer dúvida é só falar! 🚀"
        
        logging.info(f"Message received from {usuario} via {rede}")
        
        return jsonify({
            'status': 'ok',
            'resposta_automatica': resposta,
            'whatsapp_enviado': whatsapp_enviado
        })
    
    except Exception as e:
        logging.error(f"Error in webhook_chat: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
