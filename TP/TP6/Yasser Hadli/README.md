# TP6 ? Yasser Hadli

Depuis ce dossier, installer les d?pendances puis pr?parer les fichiers locaux :

```powershell
python -m pip install -r requirements.txt
python -m maintai.dataset
python -m maintai.train
Copy-Item .env.example .env
```

Modifier la cl? API dans `.env`, puis d?marrer les services :

```powershell
docker compose up -d --build
```

Interface : http://localhost:8501 ; API : http://localhost:8000/docs. Les donn?es et le mod?le sont mont?s localement et ne sont pas int?gr?s ? l?image.
