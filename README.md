# ZOUAOUI TECH PHARMA - Système de Gestion de Pharmacie Intelligent

## À propos du projet
**ZOUAOUI TECH PHARMA** est une application de bureau moderne, robuste et complète conçue pour gérer efficacement toutes les opérations d'une pharmacie. Développée en Python, elle intègre une interface utilisateur élégante et réactive (grâce à CustomTkinter) offrant une expérience fluide, avec prise en charge des thèmes clair/sombre et un support multilingue (Anglais/Français).

## 🚀 Fonctionnalités Principales

* **Point de Vente (POS) & Ventes** : Système de panier intuitif, prise en charge des lecteurs de codes-barres, calcul automatique des sous-totaux/totaux, et génération automatique de factures professionnelles au format PDF.
* **Gestion des Médicaments et des Stocks** : Ajout, modification, recherche par code-barres et suivi précis des niveaux de stock.
* **Alertes Intelligentes** : 
  * Notifications automatiques pour les stocks faibles.
  * Suivi des médicaments dont la date d'expiration est proche (moins de 30 jours).
* **Gestion des Fournisseurs & Commandes** : Annuaire des fournisseurs, liaison avec les médicaments fournis, et génération de bons de commande (Purchase Orders) en PDF.
* **Gestion des Clients** : Base de données clients détaillée et suivi de l'historique de leurs achats.
* **Rapports & Analyses Statistiques** : Rapports quotidiens et mensuels détaillés des ventes, suggestions de réapprovisionnement basées sur le stock, et exportation complète en PDF avec intégration de graphiques.
* **Gestion des Employés & Présences** : Suivi journalier et mensuel du pointage (Check-in/Check-out), gestion des employés et historique des absences.
* **Sécurité & Authentification** : Système de connexion sécurisé avec hachage des mots de passe (`bcrypt`), et contrôle d'accès strict basé sur les rôles (Administrateur vs Employé).
* **Destruction & Élimination (Disposal)** : Suivi et traçabilité des médicaments détruits ou jetés (ex: expirés, endommagés).
* **Sauvegarde & Restauration** : Système intégré de gestion des sauvegardes de la base de données pour prévenir la perte de données.
* **Personnalisation** : Configuration de l'identité visuelle de l'application (nom, sous-titre, adresse, téléphone) directement depuis les paramètres.

## 🛠️ Technologies Utilisées

* **Langage de programmation** : Python 3
* **Interface Graphique (GUI)** : CustomTkinter, Tkinter
* **Base de données** : SQLite (via gestionnaire interne MVC)
* **Génération de documents PDF** : ReportLab
* **Sécurité & Cryptographie** : bcrypt
* **Traitement d'images** : Pillow (PIL)
* **Visualisation de données** : Matplotlib

## 📋 Prérequis

Assurez-vous d'avoir [Python 3.x](https://www.python.org/downloads/) installé sur votre système.

## ⚙️ Installation

1. Clonez ce dépôt ou téléchargez les fichiers sources du projet.
2. Ouvrez un terminal (ou l'invite de commande) et naviguez vers le répertoire racine du projet :
   ```bash
   cd chemin/vers/pharmacie_product
   ```
3. Installez toutes les dépendances requises via `pip` :
   ```bash
   pip install -r requirements.txt
   ```

## 🚀 Utilisation

Pour démarrer l'application, exécutez simplement le fichier principal :
```bash
python main.py
```

### 🔐 Identifiants de connexion par défaut (Administrateur)
* **Nom d'utilisateur** : `admin`
* **Mot de passe** : `admin123`

> ⚠️ **Important** : Pour des raisons de sécurité, il est fortement recommandé de modifier le mot de passe de l'administrateur dès votre première connexion via l'interface des paramètres.

## 📁 Architecture du Projet

Le projet suit une architecture logicielle **Modèle-Vue-Contrôleur (MVC)** claire pour assurer la scalabilité et la maintenabilité :

* `main.py` : Point d'entrée principal de l'application gérant la navigation et l'initialisation.
* `model/` : Contient la logique d'accès aux données (ex: `db_manager.py`, `medicine_model.py`, `user_model.py`).
* `view/` : Contient toutes les interfaces graphiques réparties par domaine (admin, auth, dashboard...).
* `controler/` : Gère le lien entre les vues et les modèles.
* `database/` : Héberge le fichier de base de données local `pharmacy.db`.
* `localization.py` : Gère le dictionnaire des traductions (Français/Anglais).
* `backup_manager.py` : Logique de sauvegarde et restauration de la base de données.
* `reports/`, `invoices/`, `backups/`, `images/` : Dossiers de stockage des différents actifs et fichiers générés.

---
*Ce système a été conçu pour offrir la meilleure expérience possible aux pharmaciens, en automatisant et sécurisant la gestion quotidienne d'une officine.*
