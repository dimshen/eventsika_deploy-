# EventSika — Accueil panoramique

Ce dossier adapte les fichiers de la version EventSika disponible dans cette conversation. Il ne contient pas une copie de votre projet local actuel.

1. Sauvegardez votre fichier templates/pages/index.html actuel.
2. Copiez les dossiers templates et static de ce paquet dans les dossiers correspondants de votre projet.
3. Rechargez la page avec Ctrl+F5. Sur un serveur utilisant STATIC_ROOT, exécutez python manage.py collectstatic --noinput et redémarrez le service si nécessaire.

Aucun changement Python ni migration. Le contexte existant doit fournir featured_events via eligible_carousel_events(), avec carousel_tier et carousel_ends_at. Le carrousel conserve la sélection payante du serveur et parcourt Premium, VIP, puis Standard. Le serveur doit continuer à exclure les événements terminés.

Le nouveau bandeau utilise esHomePanorama et son propre JavaScript. Les anciens scripts cherchant heroCarousel ne s'y attachent pas. Ne remettez pas l'ancien include subscription_hero.html en plus du nouveau bandeau.

Le CSS est chargé dans le bloc content pour fonctionner même si votre layout ne déclare pas extra_css. Il ne modifie pas les variables du thème global. Les images restent assombries dans les deux modes pour garder le texte lisible.

Aucune nouvelle rangée de cartes n'est ajoutée. Les sections Comment ça marche, Catégories et À propos/Contact de la version disponible sont conservées. Si votre index.html contient d'autres modifications récentes, conservez votre fichier et remplacez seulement l'ancien bandeau par :

{% include "components/home_panorama.html" %}

En haut du template, après extends :
{% load static %}

Au début du bloc content, ajoutez :
<link rel="stylesheet" href="{% static 'css/home-panorama.css' %}?v=1">
<script src="{% static 'js/home-panorama.js' %}?v=1" defer></script>

Le bandeau est entièrement cliquable, sans bouton Pause ni CTA visible. Défilement toutes les 5 secondes, gestes tactiles et indicateurs. Les flèches sont latérales sur ordinateur, en bas sur mobile. L'animation s'arrête quand l'onglet ou le bandeau n'est pas visible, pendant la navigation clavier ou si la préférence système réduit les animations.

Contrôles : syntaxe JavaScript vérifiée. Django n’étant pas installé dans cet environnement, les templates n’ont pas pu être compilés ici. Aucun test dans votre serveur Django réel ni validation visuelle dans un navigateur de votre projet.
