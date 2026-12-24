# Télécommande TV

Une télécommande sur téléphone pour décodeur TV, servie par un petit relais ESP32 qui convertit le Wi-Fi en infrarouge. Elle apprend les touches de la télécommande d'origine.

Projet personnel, sans lien avec un opérateur TV. Le programme compile pour ESP32 (support Arduino 3.3.13), mais n'a pas encore été essayé sur une vraie carte.

## Matériel

- Carte ESP32 DevKit classique et câble USB de données
- Module émetteur infrarouge à 3 broches, avec transistor
- Récepteur infrarouge 38 kHz (VS1838B, KY-022)
- Quelques fils

| Module | Signal | Alimentation | Masse |
|---|---|---|---|
| Émetteur | GPIO 4 | 5V (VIN) | GND |
| Récepteur | GPIO 27 | 3V3, jamais 5V | GND |

## Installation

1. Sur un ordinateur, installer Arduino IDE et le support « esp32 » d'Espressif.
2. Ouvrir `TelecommandeTV/TelecommandeTV.ino` et remplir le nom et le mot de passe du Wi-Fi (2,4 GHz).
3. Choisir la carte « ESP32 Dev Module », puis téléverser.
4. Sur le téléphone, connecté au même Wi-Fi, ouvrir `http://telecommande.local`.
5. Sur iPhone, dans Safari : Partager, puis « Sur l'écran d'accueil ».
6. Ouvrir les réglages en haut à droite et apprendre chaque touche.

Ne publiez jamais le fichier une fois votre mot de passe Wi-Fi rempli.

`index.html` est un aperçu de l'interface. Il ne commande aucun appareil.
