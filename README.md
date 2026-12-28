# Onde : animations réactives pour Keychron K10 Pro

Deux animations RGB pour le K10 Pro **ANSI RGB**, réglables dans VIA :

**Onde** : chaque appui lance une onde de choc depuis la touche.

![Rendu 3D du K10 Pro : des ondes bleues partent des touches pressées](images/onde.webp)

**Onde heatmap** : la même, mais la couleur tire vers une 2e là où vous tapez le plus.

![Rendu 3D du K10 Pro : la zone WASD passe du bleu au rouge à force de frappe](images/onde-heatmap.webp)

Chacune existe aussi en version **inversée** : le clavier est allumé au repos et l'onde l'éteint. Avec la heatmap, elle y laisse peu à peu la 2e couleur.

## Installer

Sous Linux, clavier branché en câble :

```
./onde.py installer
```

Le script sauvegarde le firmware, les touches et les macros, installe l'Onde, puis remet tout en place. Seule manipulation : interrupteur sur OFF, maintenir Échap, interrupteur sur Cable.

Pour n'avoir que les quatre ondes, sans les animations de Keychron, ajoutez `--minimal` (à chaque mise à jour aussi) :

```
./onde.py installer --minimal
```

La touche d'éclairage passe alors par : éteint, Onde, Onde heatmap, Onde inversée, Onde heatmap inversée.

Pour revenir au firmware d'origine :

```
./onde.py revenir
```

Gardez le dossier `sauvegardes/` : il sert à ce retour. Ne le partagez pas, il contient vos macros en clair.

Si l'accès au clavier est refusé, ajoutez cette règle puis rebranchez-le :

```
echo 'KERNEL=="hidraw*", ATTRS{idVendor}=="3434", MODE="0660", TAG+="uaccess"' | sudo tee /etc/udev/rules.d/50-keychron.rules
```

## Régler dans VIA

Dans Chrome, sur https://usevia.app :

1. **Settings** : activer « Show Design tab ».
2. **Design** : cliquer « Confirm », laisser « Use V2 definitions » désactivé, puis « Load » et choisir `via/k10_pro_onde.json` (`via/k10_pro_onde_minimal.json` avec `--minimal`).
3. **Configure** : cliquer « Authorize device » et choisir le K10 Pro.
4. **Lighting > Backlight** : choisir l'effet « Onde », « Onde heatmap », « Onde inversée » ou « Onde heatmap inversée ».

| Réglage | Effet |
|---|---|
| Amplitude | Portée de l'onde, des touches voisines à tout le clavier |
| Maintenir pendant l'appui | Le fondu attend le relâchement de la touche |
| Durée du fondu | Allonge le retour au repos, jusqu'à 5 s |
| Creux devant l'onde | Anneau éteint qui détache l'onde quand on tape vite |
| Couleur 2 | Heatmap : couleur des zones très utilisées |
| Appuis avant couleur 2 | Heatmap : de 2 à 30 |
| Diffusion de la couleur 2 | Heatmap : au minimum, surtout les touches vraiment pressées ; au maximum, toute la zone de l'onde |
| Temps avant retour à la couleur 1 | Heatmap : de 0,1 s à 10 min |

Après une mise à jour de l'Onde, rechargez le fichier (étape 2).

Le Keychron Launcher n'affiche pas ces animations. Refusez ses mises à jour de firmware : elles effaceraient l'Onde.

## Modifier

Le code est dans `firmware/onde/ripple/`. Les constantes de l'animation sont en haut de `waves.c` (ondes) et de `heat.c` (heatmap). La compilation produit les deux firmwares et le fichier VIA minimal, tiré de `via/k10_pro_onde.json`. Elle demande podman et télécharge environ 500 Mo la première fois.

```
./onde.py compiler
./onde.py installer
```
