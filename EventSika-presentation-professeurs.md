# EventSika - Support de présentation


## EventSika

Plateforme de gestion et de réservation d’événements

Présentation du projet développé par DIMsHEN. Support préparé à partir du code fourni le 13 novembre 2026, puis des corrections et vérifications réalisées sur une copie isolée.


### Le besoin

Organiser un événement implique de publier des informations, suivre les places, vérifier les paiements et contrôler les entrées. Lorsque ces tâches sont dispersées, les erreurs de stock et de suivi deviennent plus difficiles à éviter.


### La solution

EventSika centralise la découverte des événements, la réservation des billets, la validation des paiements et le suivi par l’organisateur dans une application web Django.


### Objectifs du projet

Simplifier le parcours du participant ; donner à chaque organisateur un espace de gestion ; réserver les décisions administratives aux comptes autorisés ; conserver un historique des opérations.


### Une phrase pour présenter le projet

« EventSika permet de découvrir un événement, de réserver ses places et de présenter un billet QR, tandis que l’organisateur gère les inscriptions et vérifie les paiements. »


## 1. Utilisateurs et fonctionnalités


### Visiteur

Consulte les événements publiés, recherche un événement, filtre par catégorie et accède aux informations détaillées.


### Participant

Crée un compte, réserve des places, dépose un justificatif de paiement, consulte ses réservations et ses billets QR, ajoute des favoris et des commentaires.


### Organisateur

Gère ses événements et ses offres de billets, vérifie les paiements, confirme les réservations, contrôle les entrées et modère les commentaires de ses événements.


### Administrateur

Examine les demandes pour devenir organisateur, gère leur statut et valide les paiements d’abonnement. Le rôle admin métier et l’accès à l’admin Django ne sont pas automatiquement identiques.


### Parcours de réservation

Événement publié → choix du billet et de la quantité → réservation et réduction du stock → dépôt du justificatif → vérification du paiement par l’organisateur → confirmation de la réservation → billet QR → contrôle à l’entrée.

Les billets gratuits sont confirmés automatiquement. Le QR représente une réservation : le contrôle compte les entrées jusqu’à la quantité de places réservées.


## 2. Règles métier


### Abonnements des organisateurs

Sans abonnement payant actif : deux créations d’événements par année. Avec un abonnement actif : créations non limitées en nombre, mais soumises aux règles de période du service d’abonnement.

Ces montants proviennent du service actuel. Un ancien tarif Standard annuel à 900 000 Ar reste accepté pour certains paiements historiques ; il ne constitue pas le tarif courant.


### Carrousel de l’accueil

Événements publiés et non terminés, organisateurs actifs. Ordre Premium, VIP, Standard puis gratuit, avec regroupement par organisateur. Le JavaScript fourni règle les durées à 15 s, 7,5 s, 5 s et 2 s respectivement.


### Annulation et remboursement

Un participant peut annuler sa propre réservation au plus tard cinq jours avant le début de l’événement, limite incluse. Le montant remboursable est de 50 % des paiements confirmés. L’organisateur effectue le remboursement puis enregistre sa référence. Une déclaration dans le dashboard ne transfère pas l’argent.


### Commentaires et sécurité de session

Participants et organisateurs peuvent publier plusieurs commentaires ; seuls ceux approuvés par l’organisateur concerné deviennent publics. Après 15 minutes d’inactivité, la session se verrouille et demande le mot de passe ; une expiration complète reste distincte du verrouillage.


## 3. Architecture et choix techniques


### Django : modèle, vue, template

Modèles : décrivent les données et relations. Vues : contrôlent les accès, valident les opérations et préparent le contexte. Templates : affichent les pages avec HTML et les données fournies par les vues.


### Organisation du code

config/ : paramètres et routes principales. events/models.py : données métier. events/views/ : vues réparties par fonction. events/services/ : abonnements et sélection du hero. templates/ : pages et composants. static/ : CSS, JavaScript et icônes.


### Principales relations

Un utilisateur organisateur possède plusieurs événements. Un événement appartient à une catégorie et propose plusieurs billets. Une réservation relie un utilisateur à un billet et une quantité. Un paiement appartient à une réservation. Un billet électronique représente une réservation. Les avis relient utilisateur et événement.


### Technologies

Python et Django pour le serveur ; SQLite pour la base locale ; HTML, CSS et JavaScript pour l’interface ; Font Awesome pour les icônes ; Pillow pour les images ; qrcode pour les billets. Django fournit l’authentification, les sessions, les formulaires et la protection CSRF.


### Cohérence des données

Le prix est calculé côté serveur. Les opérations sensibles utilisent des transactions. Les modifications du stock utilisent une mise à jour conditionnelle avec F(). Les vues de gestion vérifient l’identité du propriétaire de l’événement.


## 4. Démonstration et bilan


### Scénario de démonstration - 5 à 8 minutes

1. Ouvrir l’accueil, changer le thème et filtrer les événements. 2. Se connecter comme participant et réserver. 3. Montrer le justificatif et expliquer la validation manuelle. 4. Passer à l’espace organisateur, valider paiement et réservation. 5. Afficher le billet QR et contrôler une entrée. 6. Montrer un commentaire en attente puis approuvé. 7. Présenter une annulation sur un autre événement à plus de cinq jours.


### Acquis à expliquer aux professeurs

Conception d’une base relationnelle ; séparation des responsabilités ; formulaires et validation ; permissions ; sessions ; transactions ; manipulation du stock ; interface responsive ; tests de règles métier.


### Ce qui a été vérifié

Contrôles Django et migrations ; compilation de 54 templates ; 16 tests existants adaptés aux règles actuelles et 12 tests de régression ; vérification de syntaxe des fichiers JavaScript et analyse des feuilles CSS. Ces contrôles ne constituent pas une validation visuelle complète ni un test de charge.


### Limites et perspectives

Paiements et remboursements manuels ; pas d’intégration bancaire ; déploiement HTTPS et protection des médias à configurer ; pas de gestion automatique de l’expiration des réservations impayées ; statistiques de revenus actuellement brutes, sans déduction des remboursements. À terme : PostgreSQL, paiement intégré, rappels et exports vérifiés.


### Conclusion à dire à l’oral

« Ce projet m’a permis de construire une application Django complète autour d’un besoin concret. La prochaine étape est de consolider le déploiement et les tests simultanés avant une utilisation réelle. »


## 5. Exemple d’introduction orale

« Bonjour. Aujourd’hui, je vous présente EventSika, une plateforme web de gestion d’événements que j’ai développée avec Python et Django. Mon objectif est de réunir dans une même application les informations sur les événements, les réservations, les paiements et le contrôle des entrées. »

« La plateforme distingue trois rôles connectés : le participant, l’organisateur et l’administrateur. Le participant choisit un événement et réserve des places. L’organisateur vérifie le paiement et confirme la réservation. Le participant obtient ensuite un billet QR qui peut être contrôlé à l’entrée. »

« Techniquement, j’ai séparé les données, les traitements et les pages. J’utilise des relations entre les modèles, des contrôles d’accès et des transactions pour limiter les incohérences de stock. L’interface propose également les modes clair et sombre et s’adapte aux petits écrans. »

« Les paiements et remboursements sont encore effectués en dehors de la plateforme : EventSika enregistre les justificatifs et leur validation. Je vais maintenant vous montrer le parcours d’une réservation. »


### Questions probables

Pourquoi Django ? Pour ses outils intégrés : ORM, authentification, formulaires, sessions et administration.

Comment éviter une réservation sur un événement non publié ? En filtrant aussi le statut côté serveur, et pas seulement en cachant le bouton.

Comment éviter deux remboursements ? En vérifiant le statut sous transaction et en n’acceptant qu’un passage de « en attente » à « effectué ».

Le paiement est-il automatique ? Non. Le dépôt et la validation sont gérés par le site ; le transfert d’argent est externe.
