# Télécommande

Pilote depuis un iPhone les écrans et box connectés au même Wi-Fi, sans ordinateur ni boîtier.

**Ouvrir : https://francoismarechal91-hash.github.io/telecommande-tv/**

`telecommande.py` tourne dans l'app gratuite a-Shell mini et affiche la télécommande dans son navigateur intégré. Python seul suffit, rien d'autre à installer.

| Appareil | Association |
|---|---|
| Samsung (Tizen, 2016 et après) | Accepter sur la télé |
| LG webOS | Accepter sur la télé |
| Android TV / Google TV | Code affiché sur la télé |
| Sony Bravia | Clé pré-partagée à créer sur la télé |
| Philips (anciens modèles) | Aucune |
| Décodeur Orange | Aucune |
| Freebox Révolution et anciennes | Code télécommande |
| Roku | Aucune |

Testé avec des appareils simulés, pas encore sur du vrai matériel.

Les autorisations données par les écrans restent sur l'iPhone, dans `.telecommande_ecrans.json` et `.telecommande_android.pem`. Ne les publiez pas.

Le dossier `infrarouge` contient le programme ESP32 pour les appareils sans commande Wi-Fi. Projet personnel, sans lien avec les marques citées.
