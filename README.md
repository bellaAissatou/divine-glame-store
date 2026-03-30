# ✨ Divine Glamé Store

> Application e-commerce Flask de mode féminine — Projet Réseaux & Conteneurisation

![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![Flask](https://img.shields.io/badge/Flask-3.0-green?logo=flask)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791?logo=postgresql)
![Nginx](https://img.shields.io/badge/Nginx-Reverse_Proxy-009639?logo=nginx)

---

## 🎯 Objectif du Projet

Divine Glamé Store est une application web e-commerce complète développée avec **Flask**, permettant la vente de vêtements et accessoires de mode féminine. Elle illustre l'utilisation des **réseaux Docker** pour la communication entre services conteneurisés.

### Problème Résolu

La plateforme permet à une boutique de mode sénégalaise de :
- Présenter son catalogue en ligne (produits, catégories, prix)
- Permettre aux clients de commander sans se déplacer
- Gérer les commandes via une API REST distribuée
- Scaler facilement grâce à la conteneurisation

---

## 🏗️ Architecture du Système

```
┌─────────────────────────────────────────────────────┐
│                   RÉSEAU DOCKER                      │
│               (172.20.0.0/16)                        │
│                                                      │
│  ┌──────────┐    ┌──────────┐    ┌──────────────┐   │
│  │  Client  │───▶│  NGINX   │───▶│  Flask App   │   │
│  │ (Browser)│    │ :80      │    │  :5000       │   │
│  └──────────┘    │ Reverse  │    │  (Gunicorn)  │   │
│                  │ Proxy    │    └──────┬───────┘   │
│                  └──────────┘           │            │
│                                         ▼            │
│                                  ┌──────────────┐   │
│                                  │ PostgreSQL   │   │
│                                  │    :5432     │   │
│                                  │  (Données    │   │
│                                  │  persistantes│   │
│                                  │  + Volume)   │   │
│                                  └──────────────┘   │
└─────────────────────────────────────────────────────┘
```

### Services et Communication Réseau

| Service | Conteneur | Port | Rôle |
|---------|-----------|------|------|
| Nginx | `divine_glame_nginx` | 80 | Reverse proxy, fichiers statiques |
| Flask | `divine_glame_web` | 5000 | Application web + API REST |
| PostgreSQL | `divine_glame_db` | 5432 | Base de données relationnelle |

**Communication inter-conteneurs** : Tous les services communiquent via le réseau Docker Bridge `divine_network`. Le nom DNS de chaque conteneur est résolu automatiquement (ex: `db:5432` depuis Flask).

---

## 🚀 Installation & Démarrage

### Prérequis

- Docker >= 24.0
- Docker Compose >= 2.0
- Git

### Démarrage Rapide

```bash
# 1. Cloner le repository
git clone https://github.com/votre-username/divine-glame-store.git
cd divine-glame-store

# 2. Lancer tous les services
docker-compose up -d --build

# 3. Vérifier que tout tourne
docker-compose ps
docker-compose logs web

# 4. Ouvrir l'application
open http://localhost
```

### Variables d'Environnement

| Variable | Défaut | Description |
|----------|--------|-------------|
| `DATABASE_URL` | `postgresql://...@db:5432/divine_glame` | URL de connexion PostgreSQL |
| `SECRET_KEY` | `divine-glame-secret-2024` | Clé secrète Flask |
| `FLASK_ENV` | `production` | Environnement Flask |
| `FLASK_DEBUG` | `false` | Mode debug |

---

## 🌐 Aspect Réseau

### Réseau Docker Bridge

```yaml
networks:
  divine_network:
    driver: bridge
    ipam:
      config:
        - subnet: 172.20.0.0/16
```

Les conteneurs communiquent par **nom de service** (DNS interne Docker) :
- `web` → résout vers l'IP du conteneur Flask
- `db` → résout vers l'IP du conteneur PostgreSQL
- `nginx` → résout vers les deux

### Flux des Requêtes

```
Client HTTP → Nginx:80 → [Proxy Pass] → Flask:5000 → PostgreSQL:5432
                      ↘ [Static Files] → /var/www/static (direct)
```

### API REST Distribuée

L'application expose une API REST consommable par d'autres services :

```
GET  /api/health          → Statut du service + DB
GET  /api/products        → Liste produits (filtrable)
GET  /api/products/:id    → Détail produit
GET  /api/categories      → Catégories disponibles
POST /api/orders          → Créer une commande
POST /api/newsletter      → S'abonner à la newsletter
```

---

## 🛠️ Technologies Utilisées

| Technologie | Rôle |
|-------------|------|
| **Flask 3.0** | Framework web Python — routes, templates Jinja2 |
| **Flask-SQLAlchemy** | ORM pour interagir avec PostgreSQL |
| **Flask-CORS** | Gestion des requêtes cross-origin (API distribuée) |
| **PostgreSQL 15** | Base de données relationnelle persistante |
| **Gunicorn** | Serveur WSGI production multi-workers |
| **Nginx** | Reverse proxy + fichiers statiques + load balancing |
| **Docker + Compose** | Conteneurisation et orchestration multi-services |
| **GitHub Actions** | CI/CD automatisé (build + push Docker Hub) |

---

## 📦 Image Docker Hub

```bash
# Pull et lancer depuis Docker Hub
docker pull votre-username/divine-glame-store:latest

docker run -d \
  -e DATABASE_URL=postgresql://user:pass@host:5432/db \
  -p 5000:5000 \
  votre-username/divine-glame-store:latest
```

---

## 🔄 CI/CD Pipeline

Le pipeline GitHub Actions (`.github/workflows/ci-cd.yml`) :

1. **Test** : Lance les tests Python avec une DB PostgreSQL de test
2. **Build** : Construit l'image Docker multi-stage optimisée
3. **Push** : Publie automatiquement sur Docker Hub à chaque `push` sur `main`
4. **Notify** : Résumé du déploiement

Pour configurer : Ajouter dans GitHub Secrets :
- `DOCKERHUB_USERNAME` — Votre username Docker Hub
- `DOCKERHUB_TOKEN` — Token d'accès Docker Hub

---

## 📁 Structure du Projet

```
divine-glame-store/
├── app/
│   ├── app.py                 # Application Flask principale
│   ├── requirements.txt       # Dépendances Python
│   ├── Dockerfile             # Image Docker de l'application
│   ├── templates/
│   │   ├── base.html          # Template de base (navbar, footer)
│   │   ├── index.html         # Page d'accueil
│   │   ├── shop.html          # Boutique avec filtres
│   │   ├── product.html       # Détail produit
│   │   ├── cart.html          # Panier
│   │   ├── checkout.html      # Commande
│   │   └── about.html         # À propos + doc API
│   └── static/                # CSS, JS, images
├── nginx/
│   └── nginx.conf             # Configuration Nginx
├── .github/
│   └── workflows/
│       └── ci-cd.yml          # Pipeline CI/CD
├── docker-compose.yml         # Orchestration multi-services
├── init.sql                   # Script d'init PostgreSQL
└── README.md
```

---

## 👤 Auteur

**Étudiant** — Projet d'examen Réseaux & Conteneurisation  
Divine Glamé Store — Mode Féminine, Dakar, Sénégal 🇸🇳

---

## 📄 Licence

MIT License — Libre d'utilisation dans un cadre académique.
