# PayeTonKawa – Microservices avec Traefik + Keycloak

Ce projet déploie une architecture micro-services avec :

* **Traefik v2.11** en reverse proxy
* **Keycloak** comme fournisseur d’identité (OIDC / JWT)
* **gateway-auth** (FastAPI) en middleware `forwardAuth` pour valider les JWT au bord
* **RabbitMQ** pour la communication asynchrone
* **Prometheus** pour la supervision
* **3 APIs FastAPI** : `product-api`, `order-api`, `customer-api`
* **PostgreSQL** pour chaque API (base isolée par réseau)

---

## Prérequis

* Docker & Docker Compose installés
* `make` (optionnel, ou un shell POSIX)

---

## Configuration

Toutes les variables sont centralisées dans le fichier `.env` (à créer à la racine).

Copiez l’exemple fourni :

```bash
cp .env.example .env
```

Ensuite, éditez `.env` pour :

* Définir les mots de passe de base de données
* Choisir les identifiants admin Keycloak
* Générer et renseigner les secrets client Keycloak
* Ajuster les rôles si nécessaire

---

## Lancer le projet

### Avec Docker Compose

```bash
docker compose build
docker compose up -d
```

### Avec le script helper

Un script `start.sh` est fourni :

```bash
./start.sh
```

Il effectue :

* `docker compose build`
* `docker compose up -d`
* Vérifie que les services critiques (`traefik`, `keycloak`, `gateway-auth`) sont up

### Arrêter le projet

```bash
docker compose down
```

---

## Keycloak

### Démarrage

* Keycloak est accessible via :
  [http://localhost:8081/auth](http://localhost:8081/auth)
* Identifiants admin par défaut (définis dans `.env`) :

  * utilisateur : `KEYCLOAK_ADMIN`
  * mot de passe : `KEYCLOAK_ADMIN_PASSWORD`

### Realm

* Le realm **`paye-ton-kawa`** est automatiquement importé au premier lancement grâce au fichier `keycloak/paye-ton-kawa.json`.
* Ce realm contient déjà les rôles et une base de configuration adaptée au projet.

### Clients

Pour sécuriser les APIs, on utilise des **clients Keycloak**. Exemple :

* **product-gw**
* **order-gw**
* **customer-gw**

Chaque client possède un **client secret** généré par Keycloak.

1. Connectez-vous à l’interface Keycloak (`http://localhost:8081/auth`).
2. Dans le menu du realm `paye-ton-kawa`, ouvrez **Clients**.
3. Cliquez sur `product-gw`.
4. Dans l’onglet **Credentials**, récupérez le **Client Secret**.
5. Reportez-le dans `.env` :

   ```dotenv
   KEYCLOAK_CLIENT_ID=product-gw
   KEYCLOAK_CLIENT_SECRET=<secret_récupéré>
   ```

Faites de même pour les autres clients (`order-gw`, `customer-gw`) si vous voulez générer des tokens propres par service.

### Obtenir un token d’accès

Exemple (password grant) :

```bash
curl -X POST \
  -d "grant_type=password" \
  -d "client_id=product-gw" \
  -d "client_secret=<client_secret>" \
  -d "username=<user>" \
  -d "password=<pass>" \
  http://localhost/auth/realms/paye-ton-kawa/protocol/openid-connect/token
```

La réponse contiendra un `access_token`.

### Utiliser le token avec une API

```bash
curl -H "Authorization: Bearer $ACCESS_TOKEN" \
     http://localhost/api/product/products/
```

---

## Routage exposé

* Keycloak : `http://localhost/auth/...`
* Product API : `http://localhost/api/product/...`
* Order API : `http://localhost/api/order/...`
* Customer API : `http://localhost/api/customer/...`
* Prometheus : `http://localhost:9090`
* RabbitMQ : `http://localhost:15672` (login/pass = app/app par défaut)

---

## Supervision

* **Traefik** expose `/metrics` pour Prometheus
* **RabbitMQ** expose `/metrics` via le plugin prometheus
* **Prometheus** est accessible sur `http://localhost:9090`

---

## Sécurité

* Le proxy **gateway-auth** vérifie tous les JWT au bord (middleware Traefik `forwardAuth`).
* Les APIs re-vérifient les claims et appliquent l’autorisation par rôle (`product:read`, `product:write`, etc.).
* Les bases sont isolées sur des réseaux internes (`*_net`).
* Les secrets sensibles (mots de passe DB, secrets clients Keycloak) doivent rester dans `.env` et **ne jamais être commités**.

# MSPR4
