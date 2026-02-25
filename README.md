# 📊 Analyste PDF — v2 (Flask)

Interface moderne et responsive, parfaite sur iPhone et ordinateur.

## 🚀 Installation & Lancement

```bash
# 1. Installer les dépendances
pip install -r requirements.txt

# 2. Configurer votre clé API Anthropic
export ANTHROPIC_API_KEY="votre-clé-api"   # Mac/Linux
set ANTHROPIC_API_KEY=votre-clé-api         # Windows CMD

# 3. Lancer le serveur
python app.py
```

## 📱 Accès depuis iPhone

1. Vérifiez que votre iPhone et votre ordinateur sont sur le **même Wi-Fi**
2. Trouvez l'IP de votre ordi :
   - Mac : `ifconfig | grep "inet "`
   - Windows : `ipconfig` → cherchez "Adresse IPv4"
3. Sur Safari iPhone : `http://[votre-ip]:5000`
   - Ex : `http://192.168.1.42:5000`

## Structure
```
pdf_analyzer_v2/
├── app.py              # Serveur Flask (backend)
├── requirements.txt    # Dépendances Python
├── README.md
└── static/
    └── index.html      # Interface web (frontend)
```
