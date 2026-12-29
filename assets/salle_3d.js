import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.module.js";

const ECHELLE = 1 / 40;
const AIDE_ROTATION = "Glissez pour tourner · boutons + et − pour zoomer · cliquez sur un objet pour le louer ou l'acheter";
const EUROS = new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR" });
const AIDE_DEPLACEMENT = "Glissez une table ou un élément pour le placer";

const matiere = (couleur, options = {}) => new THREE.MeshStandardMaterial({ color: couleur, roughness: 0.75, ...options });

// Le nom de l'article (catalogue Python) que l'on achète en cliquant sur cet objet
function marquer(objet3d, article) {
    objet3d.userData.article = article;
    return objet3d;
}

function piece(groupe, geometrie, materiau, x, y, z) {
    const maille = new THREE.Mesh(geometrie, materiau);
    maille.position.set(x, y, z);
    maille.castShadow = true;
    maille.receiveShadow = true;
    groupe.add(maille);
    return maille;
}

function boite(groupe, largeur, hauteur, profondeur, materiau, x, y, z) {
    return piece(groupe, new THREE.BoxGeometry(largeur, hauteur, profondeur), materiau, x, y, z);
}

function etiquette(groupe, texte, hauteur) {
    const toile = document.createElement("canvas");
    toile.width = 512;
    toile.height = 112;
    const contexte = toile.getContext("2d");
    contexte.fillStyle = "rgba(255, 255, 255, 0.92)";
    contexte.fillRect(16, 16, 480, 80);
    contexte.strokeStyle = "#B8975A";
    contexte.lineWidth = 3;
    contexte.strokeRect(16, 16, 480, 80);
    contexte.fillStyle = "#141210";
    contexte.font = "500 60px Rubik, Arial, sans-serif";
    contexte.textAlign = "center";
    contexte.textBaseline = "middle";
    contexte.fillText(texte, 256, 58, 460);
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(toile), depthTest: false, transparent: true }));
    sprite.position.y = hauteur;
    sprite.scale.set(2.7, 0.59, 1);
    sprite.name = "etiquette";
    sprite.renderOrder = 1;
    groupe.add(sprite);
}

const CHAISES = {
    chiavari_doree: { couleur: "#C9A45C", options: { metalness: 0.55, roughness: 0.35 }, dossier: "barreaux" },
    croisee_bois: { couleur: "#8A5A36", options: { roughness: 0.85 }, dossier: "croix" },
    napoleon_blanche: { couleur: "#F4F1EA", options: { roughness: 0.6 }, dossier: "medaillon" },
    ghost: { couleur: "#DDE7EE", options: { transparent: true, opacity: 0.35, roughness: 0.1 }, dossier: "plein" }
};

function dossier(siege, forme, materiau) {
    if (forme === "barreaux") {
        boite(siege, 0.42, 0.05, 0.05, materiau, 0, 0.95, 0.2);
        [-0.14, -0.05, 0.05, 0.14].forEach((x) => boite(siege, 0.025, 0.46, 0.025, materiau, x, 0.72, 0.2));
        return;
    }

    if (forme === "croix") {
        boite(siege, 0.42, 0.06, 0.04, materiau, 0, 0.94, 0.2);
        [1, -1].forEach((sens) => { boite(siege, 0.04, 0.55, 0.03, materiau, 0, 0.7, 0.2).rotation.z = sens * 0.68; });
        return;
    }

    if (forme === "medaillon") {
        [-0.19, 0.19].forEach((x) => boite(siege, 0.04, 0.5, 0.04, materiau, x, 0.72, 0.2));
        piece(siege, new THREE.TorusGeometry(0.14, 0.025, 8, 24), materiau, 0, 0.76, 0.2).scale.set(1, 1.3, 1);
        return;
    }

    boite(siege, 0.42, 0.5, 0.04, materiau, 0, 0.72, 0.2);
}

function chaise(groupe, x, z, angle, occupee, decor, accent) {
    const siege = new THREE.Group();
    marquer(siege, "chaise");
    const modele = CHAISES[decor.chaise] || CHAISES.napoleon_blanche;
    const materiau = matiere(modele.couleur, modele.options);
    boite(siege, 0.42, 0.06, 0.42, materiau, 0, 0.46, 0);
    dossier(siege, modele.dossier, materiau);
    [-0.17, 0.17].forEach((cote) => [-0.17, 0.17].forEach((fond) => boite(siege, 0.04, 0.44, 0.04, materiau, cote, 0.22, fond)));

    if (occupee) {
        boite(siege, 0.36, 0.04, 0.36, matiere(accent), 0, 0.51, 0);
    }

    siege.position.set(x, 0, z);
    siege.rotation.y = angle;
    groupe.add(siege);
}

function bouquetHaut(groupe, x, accent) {
    piece(groupe, new THREE.CylinderGeometry(0.05, 0.07, 0.6, 16), matiere("#FFFFFF", { transparent: true, opacity: 0.6 }), x, 1.1, 0);

    for (let index = 0; index < 7; index += 1) {
        const angle = (index / 7) * Math.PI * 2;
        piece(
            groupe, new THREE.SphereGeometry(0.09, 12, 10), matiere(index % 3 ? accent : "#FFFFFF"),
            x + Math.cos(angle) * 0.16, 1.45 + (index % 2) * 0.08, Math.sin(angle) * 0.16
        );
    }

    piece(groupe, new THREE.SphereGeometry(0.12, 12, 10), matiere("#5E7A5A"), x, 1.5, 0);
}

function bougies(groupe, x) {
    const flamme = matiere("#FFD9A0", { emissive: "#FFB955", emissiveIntensity: 1.8 });

    [[-0.15, 0.18], [0, 0.3], [0.15, 0.22]].forEach(([decalage, hauteur]) => {
        piece(groupe, new THREE.CylinderGeometry(0.035, 0.035, hauteur, 14), matiere("#FFF8EC"), x + decalage, 0.8 + hauteur / 2, 0);
        piece(groupe, new THREE.SphereGeometry(0.025, 8, 8), flamme, x + decalage, 0.83 + hauteur, 0);
    });
}

function centreDeTable(table, x, accent, modele) {
    const groupe = marquer(new THREE.Group(), "centre_de_table");
    table.add(groupe);

    if (modele === "bouquet_haut") {
        bouquetHaut(groupe, x, accent);
        return;
    }

    if (modele === "bougies") {
        bougies(groupe, x);
        return;
    }

    piece(groupe, new THREE.CylinderGeometry(0.07, 0.09, 0.26, 16), matiere("#FFFFFF", { transparent: true, opacity: 0.7 }), x, 0.92, 0);

    for (let index = 0; index < 5; index += 1) {
        const angle = (index / 5) * Math.PI * 2;
        piece(
            groupe, new THREE.SphereGeometry(0.1, 14, 10), matiere(index % 2 ? "#FFFFFF" : accent),
            x + Math.cos(angle) * 0.11, 1.09 + (index % 2) * 0.06, Math.sin(angle) * 0.11
        );
    }

    piece(groupe, new THREE.SphereGeometry(0.11, 14, 10), matiere("#5E7A5A"), x, 1.06, 0);
}

function construireTable(groupe, table, couleurs, decor) {
    const nappe = matiere(couleurs.nappe, { side: THREE.DoubleSide });
    const accent = matiere(couleurs.accent);
    const largeur = table.largeur * ECHELLE;
    const profondeur = table.profondeur * ECHELLE;

    if (table.forme === "Ronde") {
        const rayon = largeur / 2;
        piece(groupe, new THREE.CylinderGeometry(rayon, rayon, 0.05, 48), nappe, 0, 0.76, 0);
        piece(groupe, new THREE.CylinderGeometry(rayon, rayon + 0.08, 0.72, 48, 1, true), nappe, 0, 0.39, 0);
        marquer(piece(groupe, new THREE.CylinderGeometry(rayon * 0.4, rayon * 0.4, 0.01, 40), accent, 0, 0.795, 0), "nappe");

        for (let place = 0; place < table.places; place += 1) {
            const angle = (place / table.places) * Math.PI * 2;
            chaise(groupe, Math.cos(angle) * (rayon + 0.35), Math.sin(angle) * (rayon + 0.35), Math.PI / 2 - angle, place < table.occupees, decor, couleurs.accent);
        }

        centreDeTable(groupe, 0, couleurs.accent, decor.centre);
        return;
    }

    boite(groupe, largeur, 0.05, profondeur, nappe, 0, 0.76, 0);
    boite(groupe, largeur + 0.04, 0.72, profondeur + 0.04, nappe, 0, 0.38, 0);
    marquer(boite(groupe, largeur, 0.01, profondeur * 0.3, accent, 0, 0.795, 0), "nappe");
    const parCote = table.honneur ? table.places : Math.ceil(table.places / 2);

    for (let place = 0; place < table.places; place += 1) {
        const auFond = place < parCote;
        const rang = auFond ? place : place - parCote;
        const x = -largeur / 2 + (largeur / parCote) * (rang + 0.5);
        chaise(groupe, x, (auFond ? -1 : 1) * (profondeur / 2 + 0.3), auFond ? Math.PI : 0, place < table.occupees, decor, couleurs.accent);
    }

    const bouquets = Math.max(1, Math.round(largeur / 3));

    for (let index = 0; index < bouquets; index += 1) {
        centreDeTable(groupe, -largeur / 2 + (largeur / bouquets) * (index + 0.5), couleurs.accent, decor.centre);
    }
}

const ELEMENTS = {
    "Piste de danse": (groupe, l, p, couleurs) => {
        boite(groupe, l, 0.04, p, matiere("#2A2622", { metalness: 0.5, roughness: 0.25 }), 0, 0.02, 0);
        boite(groupe, l + 0.1, 0.03, p + 0.1, matiere(couleurs.accent, { metalness: 0.4 }), 0, 0.01, 0);
    },
    "DJ": (groupe, l, p, couleurs) => {
        boite(groupe, l, 1.05, p * 0.6, matiere("#141210"), 0, 0.53, 0);
        boite(groupe, l, 0.04, p * 0.62, matiere(couleurs.accent, { metalness: 0.5 }), 0, 1.07, 0);
        [-0.5, 0.5].forEach((cote) => {
            piece(groupe, new THREE.CylinderGeometry(0.17, 0.17, 0.05, 28), matiere("#4A443D"), cote, 1.12, 0);
            boite(groupe, 0.4, 1.5, 0.4, matiere("#1E1B18"), cote * (l + 0.5), 0.75, 0);
            piece(groupe, new THREE.CylinderGeometry(0.14, 0.14, 0.02, 24), matiere("#6B645C"), cote * (l + 0.5), 1.1, 0.21).rotation.x = Math.PI / 2;
        });
    },
    "Buffet": (groupe, l, p, couleurs) => {
        boite(groupe, l, 0.9, p, matiere(couleurs.nappe), 0, 0.45, 0);

        for (let plat = 0; plat < 6; plat += 1) {
            piece(
                groupe, new THREE.CylinderGeometry(0.2, 0.15, 0.1, 24), matiere(plat % 2 ? couleurs.accent : "#E6DFD4", { metalness: 0.3 }),
                0, 0.96, -p / 2 + (plat + 0.5) * (p / 6)
            );
        }
    },
    "Bar": (groupe, l, p, couleurs) => {
        boite(groupe, l * 0.7, 1.1, p, matiere("#3B2F26"), 0, 0.55, 0);
        boite(groupe, l, 0.06, p + 0.1, matiere(couleurs.accent, { metalness: 0.4, roughness: 0.35 }), 0, 1.13, 0);

        for (let verre = 0; verre < 8; verre += 1) {
            piece(
                groupe, new THREE.CylinderGeometry(0.05, 0.03, 0.2, 14), matiere("#FFFFFF", { transparent: true, opacity: 0.6 }),
                0, 1.26, -p / 2 + (verre + 0.5) * (p / 8)
            );
        }
    },
    "Photobooth": (groupe, l, p, couleurs) => {
        boite(groupe, l, 2.2, 0.06, matiere(couleurs.accent), 0, 1.1, -p / 2);
        boite(groupe, 0.3, 1.4, 0.3, matiere("#141210"), 0, 0.7, p / 2);
    },
    "Arche": (groupe, l, p, couleurs, decor) => {
        if (decor.arche === "bois") {
            const bois = matiere("#8A5A36", { roughness: 0.85 });
            [-l / 2 + 0.1, l / 2 - 0.1].forEach((cote) => boite(groupe, 0.12, 2.4, 0.12, bois, cote, 1.2, 0));
            boite(groupe, l + 0.2, 0.12, 0.14, bois, 0, 2.4, 0);
            [-1, 1].forEach((cote) => {
                boite(groupe, 0.5, 2.2, 0.02, matiere("#FFFFFF", { transparent: true, opacity: 0.55, side: THREE.DoubleSide }), cote * (l / 2 - 0.35), 1.25, 0.08);
            });
            [-l / 2 + 0.1, l / 2 - 0.1].forEach((cote) => piece(groupe, new THREE.SphereGeometry(0.2, 12, 10), matiere(couleurs.accent), cote, 2.45, 0.05));
            return;
        }

        if (decor.arche === "metal") {
            const rayon = Math.min(l / 2, 1.2);
            piece(groupe, new THREE.TorusGeometry(rayon, 0.04, 12, 64), matiere("#C9A45C", { metalness: 0.7, roughness: 0.3 }), 0, rayon + 0.05, 0);

            for (let fleur = 0; fleur < 9; fleur += 1) {
                const angle = Math.PI * 1.05 + (fleur / 9) * 0.9;
                const teinte = ["#FFFFFF", "#5E7A5A", couleurs.accent][fleur % 3];
                piece(groupe, new THREE.SphereGeometry(0.12, 12, 10), matiere(teinte), Math.cos(angle) * rayon, rayon + 0.05 + Math.sin(angle) * rayon, 0);
            }

            return;
        }

        const rayon = l / 2 - 0.1;
        const arc = piece(groupe, new THREE.TorusGeometry(rayon, 0.06, 12, 48, Math.PI), matiere(couleurs.accent, { metalness: 0.4 }), 0, 1.2, 0);
        arc.rotation.y = 0;
        [-rayon, rayon].forEach((cote) => piece(groupe, new THREE.CylinderGeometry(0.06, 0.06, 1.2, 12), matiere(couleurs.accent, { metalness: 0.4 }), cote, 0.6, 0));

        for (let fleur = 0; fleur <= 18; fleur += 1) {
            const angle = (fleur / 18) * Math.PI;
            const teinte = ["#FFFFFF", "#5E7A5A", couleurs.accent][fleur % 3];
            piece(groupe, new THREE.SphereGeometry(0.13, 12, 10), matiere(teinte), Math.cos(angle) * rayon, 1.2 + Math.sin(angle) * rayon, 0);
        }
    },
    "Gâteau": (groupe, l, p, couleurs) => {
        piece(groupe, new THREE.CylinderGeometry(l / 2, l / 2, 0.75, 36), matiere(couleurs.nappe), 0, 0.38, 0);
        [0.36, 0.27, 0.18].forEach((rayon, etage) => {
            piece(groupe, new THREE.CylinderGeometry(rayon, rayon, 0.24, 36), matiere("#FFFDF8"), 0, 0.88 + etage * 0.26, 0);
            piece(groupe, new THREE.CylinderGeometry(rayon + 0.01, rayon + 0.01, 0.04, 36), matiere(couleurs.accent), 0, 0.79 + etage * 0.26, 0);
        });
    }
};

function porte(groupe, couleurs, contreUnMur) {
    const cadre = matiere("#5B4636", { roughness: 0.6 });
    [-0.95, 0.95].forEach((cote) => boite(groupe, 0.12, 2.35, 0.14, cadre, cote, 1.18, 0));
    boite(groupe, 2.02, 0.14, 0.14, cadre, 0, 2.38, 0);

    if (contreUnMur) {
        boite(groupe, 1.78, 2.28, 0.04, matiere("#8C6E55", { roughness: 0.55 }), 0, 1.14, -0.03);
    }

    boite(groupe, 1.8, 0.015, 1.1, matiere(couleurs.accent, { roughness: 0.9 }), 0, 0.008, 0.6);
}

const HAUTEURS = { "Piste de danse": 0.6, "Arche": 3.1, "Photobooth": 2.6, "Gâteau": 1.9 };

function liberer(groupe) {
    groupe.traverse((noeud) => {
        if (noeud.geometry) noeud.geometry.dispose();
        if (noeud.material) {
            if (noeud.material.map) noeud.material.map.dispose();
            noeud.material.dispose();
        }
    });
}

function creerSalle(racine) {
    const cadre = racine.querySelector(".scene");
    const bulle = racine.querySelector(".bulle");
    const fiche = racine.querySelector(".fiche");
    const aide = racine.querySelector(".aide");
    const boutons = Object.fromEntries([...racine.querySelectorAll("button")].map((bouton) => [bouton.dataset.action, bouton]));
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 200);
    const rendu = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    rendu.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    rendu.shadowMap.enabled = true;
    rendu.shadowMap.type = THREE.PCFSoftShadowMap;
    cadre.appendChild(rendu.domElement);

    const ciel = new THREE.HemisphereLight("#FFFFFF", "#CDBFA8", 0.72);
    const soleil = new THREE.DirectionalLight("#FFF4E6", 0.38);
    soleil.position.set(-12, 20, 12);
    soleil.castShadow = true;
    soleil.shadow.mapSize.set(2048, 2048);
    soleil.shadow.bias = -0.0005;
    Object.assign(soleil.shadow.camera, { left: -28, right: 28, top: 28, bottom: -28, far: 80 });
    scene.add(ciel, soleil);

    const orbite = { cible: new THREE.Vector3(0, 0.5, 0), tour: 0, hauteur: 0.8, distance: 28 };
    const rayon = new THREE.Raycaster();
    const sol = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
    const souris = new THREE.Vector2();
    let donnees = null;
    let contenu = null;
    let guirlandes = null;
    let objets = [];
    let mode = { deplacer: false, soiree: false };
    let geste = null;
    let envoyer = () => {};
    let boucle = 0;
    let etiquettesVisibles = true;
    let surbrillance = null;

    const versX = (x) => (x - donnees.largeur / 2) * ECHELLE;
    const versZ = (y) => (y - donnees.profondeur / 2) * ECHELLE;

    function placerCamera() {
        const { cible, tour, hauteur, distance } = orbite;
        camera.position.set(
            cible.x + distance * Math.cos(hauteur) * Math.sin(tour),
            cible.y + distance * Math.sin(hauteur),
            cible.z + distance * Math.cos(hauteur) * Math.cos(tour)
        );
        camera.lookAt(cible);
    }

    function distancePour(marge) {
        const taille = Math.max(donnees.profondeur * ECHELLE * 1.15, (donnees.largeur * ECHELLE) / Math.max(camera.aspect, 0.6));
        return (taille / 2 / Math.tan((camera.fov / 2) * (Math.PI / 180))) * marge;
    }

    const vues = {
        ensemble: () => Object.assign(orbite, { tour: 0, hauteur: 0.78, distance: distancePour(1.12) }) && orbite.cible.set(0, 0, 0),
        dessus: () => Object.assign(orbite, { tour: 0, hauteur: Math.PI / 2 - 0.01, distance: distancePour(1.1) }) && orbite.cible.set(0, 0, 0),
        entree: () => {
            // À hauteur des yeux, juste après la porte, le regard vers le centre de la salle
            const x = versX(donnees.entree.x) * 0.94;
            const z = versZ(donnees.entree.y) * 0.94;
            const distance = Math.max(Math.hypot(x, z), 3);
            Object.assign(orbite, { tour: Math.atan2(x, z), hauteur: Math.asin(0.5 / distance), distance });
            orbite.cible.set(0, 1.1, 0);
        },
        invite: () => {
            const tables = donnees.objets.filter((objet) => objet.genre === "table" && !objet.honneur);
            const table = tables[tables.length - 1] || donnees.objets[0];
            Object.assign(orbite, { tour: Math.atan2(versX(table.x), versZ(table.y) + donnees.profondeur * ECHELLE), hauteur: 0.06, distance: 5 });
            orbite.cible.set(versX(table.x) * 0.8, 1.1, versZ(table.y) - 3.2);
        }
    };

    function ambiance() {
        const style = getComputedStyle(racine);
        scene.background = new THREE.Color(mode.soiree ? style.getPropertyValue("--salle-soiree").trim() : style.backgroundColor);
        ciel.intensity = mode.soiree ? 0.3 : 0.72;
        soleil.intensity = mode.soiree ? 0.08 : 0.38;
        if (guirlandes) guirlandes.visible = mode.soiree;
    }

    function montrerEtiquettes(visibles) {
        etiquettesVisibles = visibles;
        objets.forEach((groupe) => { groupe.getObjectByName("etiquette").visible = visibles; });
        const entree = contenu && contenu.getObjectByName("entree");
        if (entree) entree.getObjectByName("etiquette").visible = visibles;
    }

    function construireDecor(l, p) {
        const lieu = donnees.lieu || { sol: "#DCC8A8", murs: "#F4EEE4" };
        piece(contenu, new THREE.PlaneGeometry(l, p), matiere(lieu.sol), 0, 0, 0).rotation.x = -Math.PI / 2;
        const murs = matiere(lieu.murs);
        boite(contenu, l + 0.2, 2.8, 0.15, murs, 0, 1.4, -p / 2 - 0.08).castShadow = false;
        boite(contenu, 0.15, 2.8, p, murs, -l / 2 - 0.08, 1.4, 0).castShadow = false;
        boite(contenu, 0.15, 2.8, p, murs, l / 2 + 0.08, 1.4, 0).castShadow = false;

        guirlandes = new THREE.Group();
        construireLumieres(l, p, donnees.decor.lumiere);
        contenu.add(guirlandes);
    }

    function construireLumieres(l, p, lumiere) {
        const ampoule = matiere("#FFD9A0", { emissive: "#FFB955", emissiveIntensity: 1.6 });

        if (lumiere === "lustres") {
            const dore = matiere("#C9A45C", { metalness: 0.7, roughness: 0.3 });
            const colonnes = Math.max(1, Math.round(l / 8));
            const rangs = Math.max(1, Math.round(p / 7));

            for (let colonne = 0; colonne < colonnes; colonne += 1) {
                for (let rang = 0; rang < rangs; rang += 1) {
                    const x = -l / 2 + (colonne + 0.5) * (l / colonnes);
                    const z = -p / 2 + (rang + 0.5) * (p / rangs);
                    piece(contenu, new THREE.CylinderGeometry(0.01, 0.01, 0.5, 6), dore, x, 3.05, z);
                    piece(contenu, new THREE.TorusGeometry(0.45, 0.03, 8, 32), dore, x, 2.8, z).rotation.x = Math.PI / 2;

                    for (let pampille = 0; pampille < 8; pampille += 1) {
                        const angle = (pampille / 8) * Math.PI * 2;
                        piece(contenu, new THREE.SphereGeometry(0.05, 8, 8), ampoule, x + Math.cos(angle) * 0.45, 2.7, z + Math.sin(angle) * 0.45);
                    }

                    const halo = new THREE.PointLight("#FFE2B0", 0.5, 14, 1.4);
                    halo.position.set(x, 2.5, z);
                    guirlandes.add(halo);
                }
            }

            return;
        }

        if (lumiere === "bougies") {
            [-1, 1].forEach((cote) => [-1, 1].forEach((fond) => {
                const halo = new THREE.PointLight("#FFB955", 0.35, 12, 1.6);
                halo.position.set(cote * l / 4, 1.2, fond * p / 4);
                guirlandes.add(halo);
            }));
            return;
        }

        for (let fil = 0; fil < 4; fil += 1) {
            const z = -p / 2 + (fil + 0.5) * (p / 4);

            for (let index = 0; index <= 22; index += 1) {
                const t = index / 22;
                const boule = new THREE.Mesh(new THREE.SphereGeometry(0.05, 8, 8), ampoule);
                boule.position.set(-l / 2 + t * l, 2.9 - Math.sin(t * Math.PI) * 0.5, z);
                guirlandes.add(boule);
            }

            const halo = new THREE.PointLight("#FFC27A", 0.6, 22, 1.2);
            halo.position.set(0, 2.5, z);
            guirlandes.add(halo);
        }
    }

    function construire(nouvelles) {
        const premiere = !donnees;
        const changeTaille = donnees && donnees.profondeur !== nouvelles.profondeur;
        donnees = nouvelles;

        fermerFiche();

        if (contenu) {
            scene.remove(contenu);
            liberer(contenu);
        }

        contenu = new THREE.Group();
        objets = [];
        construireDecor(donnees.largeur * ECHELLE, donnees.profondeur * ECHELLE);

        if (donnees.entree) {
            // La porte regarde vers l'intérieur de la salle, son tapis aussi
            const entree = new THREE.Group();
            porte(entree, donnees.couleurs, donnees.entree.mur !== "devant");
            etiquette(entree, "Entrée", 2.9);
            entree.position.set(versX(donnees.entree.x), 0, versZ(donnees.entree.y));
            entree.rotation.y = { fond: 0, devant: Math.PI, gauche: Math.PI / 2, droite: -Math.PI / 2 }[donnees.entree.mur];
            entree.name = "entree";
            contenu.add(entree);
        }

        donnees.objets.forEach((objet) => {
            const groupe = new THREE.Group();

            if (objet.genre === "table") {
                construireTable(groupe, objet, donnees.couleurs, donnees.decor);
            } else {
                ELEMENTS[objet.nom](groupe, objet.largeur * ECHELLE, objet.profondeur * ECHELLE, donnees.couleurs, donnees.decor);
            }

            etiquette(groupe, objet.nom, HAUTEURS[objet.nom] || 1.85);
            groupe.position.set(versX(objet.x), 0, versZ(objet.y));
            const table = objet.forme === "Ronde" ? "table_ronde" : "table_rectangulaire";
            groupe.userData = { ...objet, article: objet.genre === "element" ? objet.nom : table };
            objets.push(groupe);
            contenu.add(groupe);
        });

        scene.add(contenu);
        ambiance();
        montrerEtiquettes(etiquettesVisibles);

        if (premiere || changeTaille) {
            dimensionner();
            vues.ensemble();
        }
    }

    function dimensionner() {
        const largeur = cadre.parentElement.clientWidth || 800;
        const hauteur = cadre.parentElement.clientHeight || 600;
        camera.aspect = largeur / hauteur;
        camera.updateProjectionMatrix();
        rendu.setSize(largeur, hauteur);
    }

    function viser(evenement) {
        const zone = rendu.domElement.getBoundingClientRect();
        souris.set(((evenement.clientX - zone.left) / zone.width) * 2 - 1, -((evenement.clientY - zone.top) / zone.height) * 2 + 1);
        rayon.setFromCamera(souris, camera);
    }

    function objetVise(evenement) {
        viser(evenement);
        const touche = rayon.intersectObjects(objets, true)[0];
        let noeud = touche && touche.object;

        while (noeud && !objets.includes(noeud)) noeud = noeud.parent;

        return noeud || null;
    }

    function pointAuSol(evenement) {
        viser(evenement);
        return rayon.ray.intersectPlane(sol, new THREE.Vector3());
    }

    function articleVise(evenement) {
        if (!donnees.achats) return null;
        viser(evenement);

        // La première chose touchée qui se vend : une chaise, un centre de table, la piste…
        for (const touche of rayon.intersectObjects(objets, true)) {
            if (touche.object.name === "etiquette") continue;
            let noeud = touche.object;

            while (noeud && !noeud.userData.article) noeud = noeud.parent;

            if (noeud && donnees.achats[noeud.userData.article]) return noeud;
            return null;
        }

        return null;
    }

    function fermerFiche() {
        fiche.style.display = "none";

        if (surbrillance) {
            surbrillance.forEach(([maille, origine]) => {
                maille.material.dispose();
                maille.material = origine;
            });
            surbrillance = null;
        }
    }

    function ligne(texte, classe) {
        const element = document.createElement("p");
        element.textContent = texte;
        if (classe) element.className = classe;
        return element;
    }

    function ouvrirFiche(noeud) {
        fermerFiche();
        const article = donnees.achats[noeud.userData.article];
        // L'objet choisi s'éclaire en doré, le temps que la fiche est ouverte
        surbrillance = [];
        noeud.traverse((maille) => {
            if (!maille.isMesh) return;
            surbrillance.push([maille, maille.material]);
            maille.material = maille.material.clone();
            maille.material.emissive = new THREE.Color("#B8975A");
            maille.material.emissiveIntensity = 0.55;
        });

        const titre = document.createElement("strong");
        titre.textContent = article.nom;
        const lien = document.createElement("a");
        lien.href = article.lien;
        lien.target = "_blank";
        lien.rel = "noopener noreferrer";
        lien.textContent = "Voir le produit";
        const fermer = document.createElement("button");
        fermer.textContent = "Fermer";
        fermer.onclick = fermerFiche;
        const actions = document.createElement("div");
        actions.className = "fiche-actions";
        actions.append(lien, fermer);

        fiche.replaceChildren(
            titre,
            ligne(`≈ ${EUROS.format(article.prix)} la pièce (location)`),
            ligne(`Dans cette salle : ${article.quantite} → ≈ ${EUROS.format(article.total)}`, "fiche-total"),
            actions
        );
        fiche.style.display = "block";
    }

    function montrerBulle(evenement) {
        const vise = objetVise(evenement);

        if (!vise || vise.userData.genre !== "table") {
            bulle.style.display = "none";
            return;
        }

        const table = vise.userData;
        const zone = rendu.domElement.getBoundingClientRect();
        const titre = document.createElement("strong");
        titre.textContent = table.nom;
        bulle.replaceChildren(titre, `${table.occupees}/${table.places} places · ${table.invites.slice(0, 12).join(", ") || "personne pour l'instant"}`);
        bulle.style.display = "block";
        bulle.style.left = `${Math.min(evenement.clientX - zone.left + 16, zone.width - 270)}px`;
        bulle.style.top = `${Math.min(evenement.clientY - zone.top + 16, zone.height - 110)}px`;
    }

    const borner = (valeur, taille, total) => Math.min(Math.max(valeur, taille / 2 + donnees.marge), total - taille / 2 - donnees.marge);

    function appuyer(evenement) {
        const vise = mode.deplacer ? objetVise(evenement) : null;
        const point = vise && pointAuSol(evenement);
        rendu.domElement.setPointerCapture(evenement.pointerId);
        geste = vise && point
            ? { groupe: vise, ecart: point.sub(vise.position) }
            : { x: evenement.clientX, y: evenement.clientY, depart: { x: evenement.clientX, y: evenement.clientY } };
        bulle.style.display = "none";
    }

    function bouger(evenement) {
        if (!geste) {
            montrerBulle(evenement);
            if (!mode.deplacer) rendu.domElement.style.cursor = articleVise(evenement) ? "pointer" : "grab";
            return;
        }

        if (geste.groupe) {
            const point = pointAuSol(evenement);
            if (!point) return;
            const objet = geste.groupe.userData;
            const x = borner((point.x - geste.ecart.x) / ECHELLE + donnees.largeur / 2, objet.largeur, donnees.largeur);
            const y = borner((point.z - geste.ecart.z) / ECHELLE + donnees.profondeur / 2, objet.profondeur, donnees.profondeur);
            geste.groupe.position.set(versX(x), 0.12, versZ(y));
            geste.position = { x: Math.round(x), y: Math.round(y) };
            return;
        }

        orbite.tour -= (evenement.clientX - geste.x) * 0.006;
        orbite.hauteur = Math.min(Math.max(orbite.hauteur + (evenement.clientY - geste.y) * 0.005, 0.05), Math.PI / 2 - 0.01);
        geste.x = evenement.clientX;
        geste.y = evenement.clientY;
    }

    function relacher(evenement) {
        if (geste && geste.groupe) {
            geste.groupe.position.y = 0;
            if (geste.position) envoyer({ nom: geste.groupe.userData.nom, ...geste.position });
        }

        // Un clic sans glisser ouvre la fiche de l'objet visé
        const clic = geste && geste.depart && Math.hypot(evenement.clientX - geste.depart.x, evenement.clientY - geste.depart.y) < 5;

        if (clic && evenement.type === "pointerup") {
            const noeud = articleVise(evenement);
            if (noeud) ouvrirFiche(noeud);
        }

        geste = null;
    }

    function zoomer(facteur) {
        orbite.distance = Math.min(Math.max(orbite.distance * facteur, 3), 70);
    }

    function basculer(nom) {
        mode = { ...mode, [nom]: !mode[nom] };
        boutons[nom].setAttribute("aria-pressed", String(mode[nom]));
        aide.textContent = mode.deplacer ? AIDE_DEPLACEMENT : AIDE_ROTATION;
        rendu.domElement.style.cursor = mode.deplacer ? "move" : "grab";
        ambiance();
    }

    function telecharger() {
        rendu.render(scene, camera);
        const lien = document.createElement("a");
        lien.href = rendu.domElement.toDataURL("image/png");
        lien.download = "salle.png";
        lien.click();
    }

    const actions = {
        deplacer: () => basculer("deplacer"),
        soiree: () => basculer("soiree"),
        plus: () => zoomer(0.85),
        moins: () => zoomer(1.18),
        image: telecharger,
        ensemble: () => { vues.ensemble(); montrerEtiquettes(true); },
        dessus: () => { vues.dessus(); montrerEtiquettes(true); },
        invite: () => { vues.invite(); montrerEtiquettes(false); },
        entree: () => { vues.entree(); montrerEtiquettes(true); }
    };
    Object.entries(boutons).forEach(([nom, bouton]) => { bouton.onclick = actions[nom]; });
    aide.textContent = AIDE_ROTATION;
    rendu.domElement.style.cursor = "grab";
    rendu.domElement.addEventListener("pointerdown", appuyer);
    rendu.domElement.addEventListener("pointermove", bouger);
    rendu.domElement.addEventListener("pointerup", relacher);
    rendu.domElement.addEventListener("pointercancel", relacher);
    rendu.domElement.addEventListener("pointerleave", () => { bulle.style.display = "none"; });
    const observateur = new ResizeObserver(() => donnees && dimensionner());
    observateur.observe(cadre.parentElement);
    const changementDeTheme = new MutationObserver(() => donnees && ambiance());
    changementDeTheme.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

    (function animer() {
        boucle = requestAnimationFrame(animer);
        if (!donnees) return;
        placerCamera();
        rendu.render(scene, camera);
    })();

    return {
        actualiser(nouvelles, rappel) {
            envoyer = rappel;
            const signature = JSON.stringify(nouvelles);
            if (signature === this.signature) return;
            this.signature = signature;
            construire(nouvelles);
        },
        fermer() {
            cancelAnimationFrame(boucle);
            observateur.disconnect();
            changementDeTheme.disconnect();
            if (contenu) liberer(contenu);
            rendu.dispose();
            rendu.domElement.remove();
        }
    };
}

const salles = new WeakMap();

export default function ({ data, parentElement, setTriggerValue }) {
    const racine = parentElement.querySelector(".salle");

    if (!salles.has(racine)) {
        try {
            salles.set(racine, creerSalle(racine));
        } catch (erreur) {
            racine.querySelector(".aide").textContent = "La 3D n'est pas disponible dans ce navigateur (WebGL désactivé).";
            return undefined;
        }
    }

    const salle = salles.get(racine);
    salle.actualiser(data, (deplacement) => setTriggerValue("deplacement", deplacement));

    return () => {
        salle.fermer();
        salles.delete(racine);
    };
}
