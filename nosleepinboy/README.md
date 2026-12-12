# Nosleepinboy, site de réservation de PS5

Site de location de PS5 : réservation de créneaux, paiement en ligne (Stripe), caution par empreinte bancaire, pièce d'identité, compte client automatique, factures PDF, emails et espace admin.

## Ce que fait le site

| Côté client | Côté admin (`/admin`) |
|---|---|
| Calendrier des disponibilités en temps réel (1 console, 2 h de battement entre deux locations) | Tableau de bord : CA du mois, prochains retraits, consoles dehors, alertes |
| Retrait de 12 h à minuit, location par tranche de 24 h (30 € semaine / 50 € week-end) | Fiche réservation : console remise / rendue, pièce d'identité, notes |
| Point de retrait au choix | Caution : bloquer, libérer, ou retenir un montant avec motif |
| Infos + pièce d'identité (mineur : responsable légal obligatoire) | Annuler et rembourser (montant libre) |
| Paiement 100 % à la réservation, carte enregistrée pour la caution | Calendrier du mois + blocage de périodes (vacances, réparation) |
| Compte créé automatiquement, connexion par lien email (sans mot de passe) | Réglages : prix, jours week-end, horaires, caution, annulation, jeux, points de retrait, infos légales |
| Annulation en ligne : 100 % jusqu'à 3 h avant, 50 % ensuite, 0 % après l'heure de retrait | Journal des emails envoyés |
| Facture PDF par email + avoir en cas de remboursement | |

**Automatique (tous les jours à 9 h) :** empreinte de caution posée avant le retrait, rappel la veille, alerte si une empreinte va expirer, suppression des pièces d'identité 30 jours après la location (RGPD).

### Comment marche la caution

1. Au paiement, la carte du client est enregistrée chez Stripe (jamais chez nous).
2. Dans les 5 jours avant le retrait, une **empreinte de 200 €** est posée : le montant est bloqué, **pas débité**.
3. Si la banque demande une validation (3D Secure), le client reçoit un lien par email pour la valider.
4. Au retour : **« Libérer la caution »** (rien n'est débité) ou **« Retenir »** un montant avec un motif (le client est prévenu).

⚠️ Une empreinte bancaire ne tient qu'environ **7 jours**, d'où la durée maximale de location réglée à 3 × 24 h.

## Lancer en local (mode démo)

```bash
cd nosleepinboy
npm install
cp .env.example .env.local    # puis mettre ADMIN_PASSWORD et SESSION_SECRET
npm run dev                   # http://localhost:3000, admin sur /admin
```

Sans clés Stripe, le site est en **mode démo** : le paiement est simulé. Sans clé Resend, les emails ne partent pas mais sont lisibles dans `/admin/emails`.

## Mise en ligne, étape par étape

### 1. Stripe (paiement)
1. Crée un compte sur stripe.com et active-le : statut (micro-entreprise), SIRET, RIB.
2. **Paramètres → Moyens de paiement** : active **Carte** (Apple Pay et Google Pay en bonus). Laisse le reste désactivé : la caution nécessite une carte.
3. **Développeurs → Clés API** : copie la clé secrète (`sk_live_…`, ou `sk_test_…` pour tester).
4. **Développeurs → Webhooks → Ajouter un endpoint** : `https://nosleepinboy.com/api/stripe/webhook`, avec les événements :
   `checkout.session.completed`, `checkout.session.async_payment_succeeded`, `checkout.session.expired`, `payment_intent.canceled`,
   et pour l'abonnement au club : `customer.subscription.created`, `customer.subscription.updated`, `customer.subscription.deleted`, `invoice.paid`.
   Copie le « Secret de signature » (`whsec_…`).
5. **Paramètres → Billing → Portail client** : active le portail et enregistre-le (c'est là que les membres du club changent de carte, téléchargent leurs factures et résilient).
   Dans **Paramètres → Billing → Abonnements et e-mails**, active les e-mails de paiement échoué et de carte expirée.

### 2. Turso (base de données, gratuit)
1. Crée un compte sur turso.tech, puis une base (région Paris si possible).
2. Copie l'URL (`libsql://…`) et crée un token.

### 3. Resend (emails, gratuit jusqu'à 3 000 par mois)
1. Crée un compte sur resend.com et ajoute le domaine **nosleepinboy.com** (région Europe). Resend affiche 3 ou 4 enregistrements DNS (SPF, DKIM, MX d'envoi) : ajoute-les chez ton registrar, puis clique « Verify ».
2. Crée une clé API.

### 4. Hébergement
Le plus simple est **Vercel** : importe ce dépôt GitHub, mets le **Root Directory** sur `nosleepinboy` et renseigne les variables ci-dessous.
> ⚠️ Le plan gratuit de Vercel (Hobby) est réservé à un usage **non commercial**. Pour une activité payante, il faut le plan Pro (environ 20 $/mois), ou un autre hébergeur Next.js (Netlify, Railway, Render…).

Variables d'environnement (voir `.env.example`) :

| Variable | Valeur |
|---|---|
| `SITE_URL` | `https://nosleepinboy.com` |
| `SESSION_SECRET` (facultatif) | longue chaîne aléatoire ; sinon dérivée du jeton de la base |
| `ADMIN_PASSWORD` | ton mot de passe admin (solide !) |
| `CRON_SECRET` | chaîne aléatoire (Vercel l'utilise pour le cron quotidien) |
| `DATABASE_URL` / `DATABASE_AUTH_TOKEN` | Turso |
| `STRIPE_SECRET_KEY` / `STRIPE_WEBHOOK_SECRET` | Stripe |
| `STRIPE_CLUB_PRICE_ID` (facultatif) | ID d'un prix mensuel créé dans Stripe ; sinon le prix du club réglé dans l'admin est utilisé |
| `RESEND_API_KEY` / `EMAIL_FROM` | Resend, ex. `Nosleepinboy <contact@nosleepinboy.com>` |

### 5. Brancher nosleepinboy.com
1. Sur Vercel : **Project → Settings → Domains**, ajoute `nosleepinboy.com` puis `www.nosleepinboy.com` (choisis « redirect to nosleepinboy.com »).
2. Chez ton registrar (là où tu as acheté le domaine), dans la zone DNS :
   - enregistrement **A** pour `@` → `76.76.21.21`
   - enregistrement **CNAME** pour `www` → `cname.vercel-dns.com`
   (Vercel affiche les valeurs exactes à utiliser si elles diffèrent ; supprime les anciens A/CNAME de `@` et `www` qui pointent vers une page de parking.)
   **Sur Namecheap** : Domain List → **Manage** à côté de nosleepinboy.com → onglet **Advanced DNS**. Supprime les lignes de parking
   (`CNAME www → parkingpage.namecheap.com` et `URL Redirect @`), puis **Add new record** : `A Record`, Host `@`, Value `76.76.21.21` ;
   `CNAME Record`, Host `www`, Value `cname.vercel-dns.com`. TTL : Automatic. Pour les lignes Resend, n'écris dans « Host » que la partie
   avant le domaine (ex. `resend._domainkey`, `send`) : Namecheap ajoute `.nosleepinboy.com` tout seul.
   Pour recevoir les emails sur `contact@nosleepinboy.com` gratuitement : Advanced DNS → **Mail Settings** → « Email Forwarding »,
   puis onglet Domain → **Redirect Email** → alias `contact` vers ta boîte Gmail.
3. Le certificat HTTPS se crée tout seul. Mets `SITE_URL=https://nosleepinboy.com` dans les variables, puis redéploie.
4. Dans le lien de ta bio Instagram, mets `https://nosleepinboy.com/insta`.

Le cron quotidien est déclaré dans `vercel.json`. Ailleurs, programme un appel quotidien à `https://nosleepinboy.com/api/cron?key=CRON_SECRET` (cron-job.org par exemple).

### 5. Dans `/admin/réglages`, avant d'ouvrir
- Tes **points de retrait** (nom + adresse).
- **Infos entreprise** : nom, SIRET, adresse, email et téléphone de contact. Elles apparaissent sur les factures et les mentions légales.
- L'**email qui reçoit les notifications** de nouvelles réservations.

### 6. Pages légales
Les CGL, mentions légales et la page confidentialité sont des **brouillons** : les infos manquantes apparaissent surlignées en jaune. À faire valider, en particulier : la règle de retard, l'absence de droit de rétractation et le **médiateur de la consommation** (obligatoire pour vendre aux particuliers).

## Technique

Next.js 16, React 19, Tailwind 4, libSQL/Turso (SQLite), Stripe Checkout (`setup_future_usage` + PaymentIntent `capture_method: manual` pour l'empreinte), Resend, pdf-lib. Les heures sont gérées en `Europe/Paris`.
