# Décisions techniques

Chaque décision : le problème, le choix, ce qu'il coûte. Le détail de chaque étape est dans `REFONTE_PLAN.md`.

## 1. Streamlit pour l'interface

- **Problème** : livrer une application complète en Python, sans front séparé.
- **Choix** : Streamlit.
- **Coût** : tout le script est relancé à chaque action ; l'état vit dans `st.session_state`.

## 2. Un contexte partagé au lieu de l'héritage

- **Problème** : `InterfaceUtilisateur` héritait de 11 classes. Toutes les méthodes partageaient le même espace de noms, au risque qu'une vue en écrase une autre (c'est arrivé avec `afficher_liens` pendant `feature/securite`).
- **Choix** : `Contexte` (`ui/contexte.py`) porte l'état du dossier ouvert. Chaque vue est un objet qui le reçoit (`VueBudget(ctx)`). C'est de la composition.
- **Coût** : on écrit `self.ctx.budget` au lieu de `self.budget`.

## 3. Le code métier ne connaît pas Streamlit

- **Choix** : `metier/` et `donnees/` n'importent ni `ui/` ni Streamlit. Ils se testent sans navigateur et sont vérifiés par mypy.
- **Coût** : les données passent par des appels explicites entre couches.

## 4. SQLite, une ligne par rubrique

- **Problème** : une coupure pendant l'écriture d'un fichier JSON pouvait le corrompre.
- **Choix** : SQLite avec transactions ; le contenu d'une rubrique reste du JSON dans une colonne.
- **Alternative écartée** : une table par objet. Elle permettrait des requêtes et des clés étrangères, inutiles tant que chaque classe lit et écrit sa rubrique entière.
- **Coût** : si deux fenêtres modifient la même rubrique, la dernière sauvegarde gagne.

## 5. Pas de RAG sur les documents du dossier

- **Choix** : les documents du dossier (contrats, devis reçus) sont seulement rangés dans Budget & devis › Documents. L'assistant répond à partir des données structurées du dossier, avec ses outils.
- **Pourquoi** : un RAG avait été fait avec le pipeline du cours, puis retiré sur conseil du professeur : pour un outil d'organisation d'événements, il n'apporte pas assez.
- **Gain** : plus de PyTorch, de ChromaDB ni de modèle d'embedding à télécharger ; moins d'appels au LLM.

## 6. Les garde-fous sont dans le code, pas seulement dans le prompt

- **Problème** : l'IA pourrait modifier le dossier sans accord, ou un client pourrait lui demander des actions.
- **Choix** : `Outils.est_permis` filtre les outils selon l'espace ; les vues partagées n'ont que des outils de consultation. Toute écriture demande un « oui » explicite. Aucun message n'est envoyé par l'application.
- **Coût** : une confirmation de plus avant chaque action.

## 6 bis. Publication Instagram

- **Problème** : publier sur Instagram demandait de télécharger la photo, de copier la légende et d'ouvrir l'application ; les avis, sans image, ne pouvaient pas devenir des posts.
- **Choix** : `metier/instagram.py` publie par l'API Instagram (création du conteneur, attente, publication, lien du post) quand `INSTAGRAM_TOKEN`, `INSTAGRAM_USER_ID` et `AURORE_URL_PUBLIQUE` sont renseignés ; sinon le flux manuel reste en place. Chaque publication demande un clic puis une confirmation, et seules les photos autorisées par le droit à l'image sont proposées. Un avis devient une carte témoignage dessinée avec Pillow. Le jeton passe dans l'en-tête des requêtes, jamais dans l'adresse.
- **Exception assumée à la décision 6** : c'est le seul envoi fait par l'application elle-même, toujours à l'initiative de l'organisateur ; l'IA n'a aucun outil pour publier.
- **Alternative écartée** : héberger l'image chez un service tiers pour publier depuis un ordinateur local. Les photos des clients seraient parties chez un prestataire de plus.
- **Coût** : il faut un compte Instagram professionnel, une application Meta et une application en ligne ; l'image est publique quelques secondes dans `static/publications/`. La police de la carte est celle livrée avec Streamlit (Source Serif, licence OFL) : si une mise à jour la déplace, la carte retombe sur la police de Pillow, sans accents. L'API réelle n'a pas été testée faute de compte : les tests simulent ses réponses.

## 7. Mot de passe, code et lien du client

- **Choix** : scrypt et sel pour le mot de passe. Pour le client, un jeton aléatoire de 256 bits (le lien) et un code de 10 caractères (environ 50 bits), dont seules les empreintes sont stockées ; les essais sont limités. Le dossier vient de l'accès enregistré, jamais de l'adresse.
- **Alternative écartée** : un compte avec mot de passe pour chaque client, trop lourd pour un usage ponctuel. Un espace Prestataire a existé puis a été retiré : beaucoup de code et de risques de fuite pour peu d'usage, l'organisateur écrit aux prestataires depuis Messages. La page Prestataires (le carnet) a ensuite quitté le menu : les documents du dossier passent dans Budget & devis, et les conflits « réservé deux fois » mènent aux devis du dossier.
- **Coût** : un code ou un lien transféré fonctionne pour qui le reçoit. Il expire et se révoque.

## 8. Données personnelles

- **Choix** : les allergies ne sont transmises qu'au traiteur, et seulement avec le consentement. L'IA ne peut ni accorder un consentement ni effacer une allergie. Export et suppression par dossier.
- **Coût** : les conversations sont traitées par Groq, un service extérieur.

## 9. Tests

- **Choix** : tests unitaires pour le métier, AppTest pour les écrans, faux modèle pour le RAG, aucun appel réel à Groq. Les tests écrivent dans un dossier temporaire (`AURORE_DONNEES`). La CI refuse une couverture sous 80 %.
- **Coût** : la qualité des réponses du LLM n'est pas testée automatiquement ; elle a été vérifiée à la main.

## 10. Feature flags

- **Choix** : les fonctions en attente (Pinterest, recommandations) sont désactivées dans `config/features.py`, pas supprimées.
- **Coût** : ce code reste à maintenir et il est moins testé.

## 11. Un menu latéral maison plutôt que `st.navigation`

- **Problème** : la navigation native de Streamlit efface les paramètres de l'adresse en changeant de page, donc le jeton `?acces=` des liens privés.
- **Choix** : un menu de boutons dans la barre latérale ; la page ouverte est dans `st.session_state`.
- **Coût** : pas d'adresse propre à chaque page.

## 12. Un système de design

- **Choix** : couleurs, échelle typographique et styles dans `ui/theme.css` ; composants dans `ui/design.py`. Un test vérifie le contraste WCAG AA des couleurs de texte et l'absence de style ailleurs.
- **Coût** : `.streamlit/config.toml` répète les couleurs, Streamlit ne lisant pas les variables CSS (un test vérifie qu'elles concordent). Les sélecteurs CSS dépendent de la structure interne de Streamlit, d'où la version figée.

## 13. Salle en 3D interactive

- **Choix** : `metier/salle.py` calcule la disposition sans interface ; le plan 2D et la scène Three.js dessinent les mêmes objets. Un composant Streamlit v2 renvoie chaque déplacement à Python, qui le vérifie avant de l'enregistrer.
- **Alternative écartée** : une image générée par IA. Elle demanderait un autre fournisseur que Groq et ne respecterait ni le nombre de tables ni les places.
- **Coût** : Three.js (version figée) est chargé depuis jsDelivr, donc la 3D demande internet et fait confiance à ce service. Le navigateur doit accepter WebGL.

## 13 bis. Plan de salle à partir d'une photo

- **Problème** : saisir à la main la taille de la salle, les tables et leur place est long, alors que l'organisateur a souvent un plan du lieu ou une photo.
- **Choix** : le modèle vision de Groq déjà utilisé pour les photos décrit la salle en JSON, et `metier/plan_photo.py` traduit cette description en salle AURORE (tables, éléments, positions, dimensions). La 3D existante la dessine sans changement : seule la largeur de la salle, jusque-là fixe, vient désormais des données. L'organisateur relit chaque valeur avant de créer le plan.
- **Alternative écartée** : reconstruire la salle en vraie 3D à partir de la photo (photogrammétrie, modèles « image vers 3D »). Ces outils sont lourds ou payants, demandent plusieurs photos et donnent un maillage brut qu'on ne pourrait ni modifier ni relier au plan de table.
- **Photos** : essayé sur de vraies photos de salles, le seul modèle vision de Groq (`qwen3.8-27b`) voit bien le style, les couleurs, la forme des tables, la table d'honneur et le DJ, mais compte mal les tables (3 ou 4 pour une douzaine), les situe mal et ne répond pas pareil d'une lecture à l'autre. Lire plusieurs fois et garder l'avis majoritaire a été essayé puis abandonné : la formule gratuite limite le modèle à 7 000 jetons d'entrée par minute (une lecture en coûte environ 2 500), et surtout 1 000 jetons de réponse par minute et 200 000 jetons par jour : Groq faisait attendre jusqu'à plusieurs minutes, sans corriger le compte. La réponse demandée est donc compacte (une forme et un nombre de places communs, des centres [x, y]) et une seule lecture suffit. Sur une photo, AURORE garde donc le nombre de tables (au moins assez pour les invités), les éléments, l'entrée et les couleurs, et dispose les tables elle-même ; les positions ne viennent que d'un plan ou d'un croquis vu de dessus, que le modèle lit fidèlement.
- **Alternative écartée** : un modèle vision plus fort (Gemini, GPT, Claude). Il demanderait une deuxième clé et un deuxième fournisseur, payant au-delà d'un quota gratuit.
- **Entrée et description** : l'entrée devient une donnée de la salle (un mur et une place le long de ce mur), dessinée en 2D et en 3D. La description de la disposition par rapport à l'entrée est calculée en Python à partir des positions plutôt que rédigée par l'IA : elle ne peut pas contredire le plan et se met à jour à chaque déplacement.
- **Coût** : les dimensions lues sur une photo sont une estimation ; elles sont fiables seulement sur un plan coté. Les éléments que la 3D ne sait pas dessiner (scène, estrade) sont ignorés et peuvent être cités dans les remarques de l'IA.

## 13 ter. Plan de salle achetable

- **Problème** : voir la salle ne suffit pas ; il faut ensuite louer ou acheter tout ce qu'on y voit, et savoir combien en prendre.
- **Choix** : chaque morceau de la 3D porte le nom de son article (chaise, table ronde, nappe, centre de table, piste de danse…). Un clic sans glisser lance un rayon depuis la souris (le même raycaster que pour déplacer les tables) et ouvre la fiche du premier article touché. Les quantités, les prix et les liens sont calculés en Python par `ListeAchats` à partir de la disposition, puis envoyés à la 3D avec la salle : le JavaScript affiche, il ne calcule rien.
- **Alternative écartée** : des liens vers les pages de produits d'une boutique. Ils cassent dès que la boutique change son catalogue, et choisir une enseigne n'est pas notre rôle. Le lien ouvre donc une recherche de produit, toujours valide.
- **Coût** : les prix sont indicatifs (des prix moyens de location pour une journée) et ne remplacent pas un devis.

## 14. Images du moodboard avec Openverse

- **Problème** : le moodboard n'avait que du texte et des couleurs ; les services de génération d'images et l'API Pinterest sont payants ou fermés.
- **Choix** : `metier/images.py` cherche des images sous licence Creative Commons sur Openverse, sans clé. Groq écrit trois recherches en anglais par élément, de la plus précise à la plus générale, car le catalogue est surtout décrit en anglais. Un filtre sur le titre écarte les photos hors sujet. Les images sont téléchargées, recadrées et stockées dans le dossier du client.
- **Alternative écartée** : raccourcir une recherche mot par mot quand elle donne trop peu d'images. Essayé : « burgundy décor » devenait « décor », et la Bourgogne remplaçait le bordeaux.
- **Alternative écartée** : afficher les images depuis leur adresse d'origine, sans les télécharger. Le PDF aurait demandé internet, et une image retirée du site d'origine aurait disparu du moodboard.
- **Coût** : la pertinence dépend des mots-clés et des descriptions d'Openverse ; sans clé, Openverse limite le nombre de requêtes (une par élément, soit six par moodboard). Les licences NC interdisent un usage commercial : les images servent d'inspiration privée avec les clients, pas de publication.

## 15. Google Agenda à la place d'Outlook

- **Problème** : la synchronisation passait par Outlook installé sur Windows (`pywin32`, COM). Elle ne marchait ni sur Mac ou Linux, ni en ligne, et demandait Outlook sur la machine.
- **Choix** : `llm/google_agenda.py` utilise l'API Google Calendar avec un identifiant OAuth « application de bureau ». L'accès est limité à `calendar.events`. La première autorisation ouvre le navigateur, puis le jeton est gardé dans `token.json` ; s'il est expiré ou révoqué, la fenêtre se rouvre. Chaque rendez-vous envoyé garde l'identifiant Google de son événement (`google_id`) : un rendez-vous n'est jamais envoyé deux fois, même si la synchronisation s'interrompt en route. Les outils de l'agent deviennent `google_agenda` et `google_creer_rdv`, avec la même confirmation qu'avant.
- **Abandonné** : les brouillons de mails dans Outlook (`outlook_brouillon`). Google Agenda n'a pas d'équivalent ; les brouillons demanderaient l'API Gmail, une autorisation de plus que l'agenda.
- **Coût** : l'autorisation se fait dans le navigateur de la machine qui fait tourner AURORE, donc la fonction convient à un usage local, pas à un hébergement partagé. Tant que l'application Google est « En test », le jeton expire après 7 jours. Les rendez-vous déjà envoyés à Outlook n'ont pas de `google_id` : ils partent vers Google à la première synchronisation.

## 16. Secrétariat automatisé : trois agents pour un rendez-vous client

- **Problème** : l'organisateur est souvent en rendez-vous quand un client veut le voir. Prendre un créneau demandait des allers-retours de messages. Siri ou un assistant vocal crée un événement, mais ne sait ni pour quel client, ni si l'organisateur est pris avec un autre.
- **Choix** : le client réserve lui-même depuis son espace, par la page Rendez-vous ou par la discussion. `llm/secretariat.py` enchaîne trois agents : disponibilités (agenda d'AURORE de tous les clients et Google Agenda), réservation (événement Google avec lien Meet, et rendez-vous dans AURORE), notification (invités et texte de l'invitation). Les règles de créneau sont du code testé (`metier/creneaux.py`), pas une consigne au LLM.
- **Garde-fous** : `demander_rdv` est le seul outil d'écriture de l'espace client, et l'organisateur ne l'a pas. Le client apprend seulement si un moment est libre, jamais avec qui l'organisateur est pris. L'invitation est lue par le client : elle ne contient ni budget ni honoraires. Trois rendez-vous à venir au plus par client.
- **Pourquoi pas l'API Gmail** : Google envoie lui-même l'invitation aux invités (`sendUpdates="all"`). L'accès déjà accordé (`calendar.events`) suffit, sans autorisation de plus.
- **Coût** : l'organisateur ne valide pas avant : un créneau libre est réservé tout de suite. Il peut le supprimer depuis Planning, et Google prévient alors les invités s'il le supprime aussi dans Google Agenda.

## 17. Envies du client : de vraies photos plutôt qu'un générateur d'images

- **Problème** : le client a souvent ses idées sur Pinterest pendant que l'organisateur est occupé. Les mariés ne veulent pas d'un moodboard généré par IA : une image générée montre un décor qui n'existe pas et qu'aucun prestataire ne peut reproduire.
- **Choix** : le client dépose ses photos dans son espace. `llm/envies.py` enchaîne trois agents : style (modèle de vision, qui lit les photos), propositions (vraies photos libres de droits d'Openverse, une par élément), notification (récapitulatif dans AURORE et par e-mail). L'IA sert à comprendre le goût du client et à chercher, pas à fabriquer des images.
- **Retour du client** : « J'aime » garde la photo dans son dossier, « Je n'aime pas » l'écarte, et une photo déjà notée n'est plus proposée. L'organisateur voit les deux listes.
- **E-mail** : par SMTP (`llm/courriel.py`), avec un mot de passe d'application écrit dans `.env` par l'organisateur. Pas d'API Gmail ni Outlook : une seule configuration, et l'envoi marche avec n'importe quelle boîte. Sans serveur configuré, ou si l'envoi échoue, les envies restent visibles dans AURORE (cloche et Moodboard) : rien ne se perd.
- **Pinterest** : le lien du tableau est transmis, mais pas lu. Lire les épingles demande l'API Pinterest et une autorisation OAuth du client (étape suivante).
- **Coût** : Openverse a moins de photos de mariage que Pinterest. Le modèle de vision lit 4 photos au plus par analyse (limite de Groq).

## 18. Habillage de la salle : l'IA choisit, la 3D dessine

- **Problème** : une salle vide en 3D ne montre pas au client à quoi ressemblera son mariage. Le prof proposait un outil qui habille une salle d'après le goût du client.
- **Choix** : un catalogue de lieux donne les dimensions et les matières de la salle. L'agent décorateur lit le style (moodboard ou envies du client) et choisit parmi des options fermées : 4 chaises, 3 centres de table, 3 éclairages, 3 arches, et 2 couleurs de la palette. La 3D (`assets/salle_3d.js`, three.js) dessine chaque option avec des formes simples.
- **Pourquoi des options fermées** : un modèle 3D généré par IA à partir d'une photo serait lent, payant, et impossible à acheter. Avec un catalogue fermé, chaque objet dessiné a un prix et un lien dans la liste d'achats, et une réponse hors catalogue de l'IA est simplement ignorée.
- **Sans IA** : si Groq ne répond pas, des règles sur les mots du style donnent un habillage cohérent. La démo ne tombe jamais en panne.
- **Coût** : les lieux sont fictifs (pas de partenariat avec de vrais domaines). Les objets 3D restent stylisés, pas photoréalistes.

