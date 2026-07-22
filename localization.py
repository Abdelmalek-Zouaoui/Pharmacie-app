"""
localization.py
---------------
Central translation dictionary for the Smart Pharmacy Management System.

Usage
-----
    from localization import t, LANGUAGES

    # Get a string in the current language:
    label = t("dashboard", "fr")          # → "Tableau de bord"
    label = t("dashboard", "en")          # → "Dashboard"

    # Iterate available languages:
    LANGUAGES  →  ["English", "Français"]
    LANG_CODES →  {"English": "en", "Français": "fr"}
"""

# ── Available language display names and their codes ──────────────────────
LANGUAGES  = ["English", "Français"]
LANG_CODES = {"English": "en", "Français": "fr"}


# ── Master translation table ───────────────────────────────────────────────
# Every key maps to {"en": ..., "fr": ...}
# Add new keys here; every view should look up its strings via t(key, lang).

LOCALIZATION: dict[str, dict[str, str]] = {

    # ── Navigation / Sidebar ─────────────────────────────────────────────
    "nav_dashboard":    {"en": "Dashboard",      "fr": "Tableau de bord"},
    "nav_medicines":    {"en": "Medicines",       "fr": "Médicaments"},
    "nav_sales":        {"en": "Sales",           "fr": "Ventes"},
    "nav_users":        {"en": "Users",           "fr": "Utilisateurs"},
    "nav_reports":      {"en": "Reports",              "fr": "Rapports"},
    "nav_suppliers":    {"en": "Suppliers",             "fr": "Fournisseurs"},
    "nav_attendance":   {"en": "Attendance",            "fr": "Présences"},
    "nav_customers":    {"en": "Customers",             "fr": "Clients"},
    "nav_reports":      {"en": "Reports",               "fr": "Rapports"},
    "nav_disposal":     {"en": "Disposal Log",          "fr": "Journal de rebut"},
    "nav_settings":     {"en": "Settings",        "fr": "Paramètres"},
    "nav_logout":       {"en": "Logout",          "fr": "Déconnexion"},
    "admin_user":       {"en": "Admin User",      "fr": "Administrateur"},
    "language":         {"en": "Language",        "fr": "Langue"},

    # ── Dashboard ────────────────────────────────────────────────────────
    "dashboard_title":  {"en": "Dashboard Overview",  "fr": "Vue d'ensemble"},
    "btn_refresh":      {"en": "⟳  Refresh",          "fr": "⟳  Actualiser"},
    "today":            {"en": "📅  Today",             "fr": "📅  Aujourd'hui"},
    "ai_insights":      {"en": "✨  AI Insights",       "fr": "✨  IA Insights"},
    "recent_tx":        {"en": "🗒  Recent Transactions","fr": "🗒  Transactions récentes"},

    # ── Stat Cards ───────────────────────────────────────────────────────
    "card_total":       {"en": "Total Medicines",  "fr": "Total médicaments"},
    "card_total_sub":   {"en": "Items in stock",   "fr": "Articles en stock"},
    "card_low":         {"en": "Low Stock",        "fr": "Stock faible"},
    "card_low_sub":     {"en": "Need restocking",  "fr": "À réapprovisionner"},
    "card_expiring":    {"en": "Expiring Soon",    "fr": "Expire bientôt"},
    "card_expiring_sub":{"en": "Within 30 days",   "fr": "Dans 30 jours"},
    "card_sales":       {"en": "Today's Sales",    "fr": "Ventes du jour"},
    "card_sales_sub":   {"en": "DZD revenue",      "fr": "Chiffre d'affaires"},
    "card_out":         {"en": "Out of Stock",     "fr": "Rupture de stock"},
    "card_out_sub":     {"en": "Quantity is zero", "fr": "Quantité nulle"},

    # ── Medicine List ────────────────────────────────────────────────────
    "med_list_title":   {"en": "💊  Medicine Catalogue",    "fr": "💊  Catalogue médicaments"},
    "med_list_sub":     {"en": "Browse, search and manage your pharmacy stock",
                         "fr": "Parcourir, rechercher et gérer votre stock"},
    "search_placeholder":{"en": "🔍   Search by name, barcode or generic name…",
                          "fr": "🔍   Rechercher par nom, code-barres ou DCI…"},
    "btn_add_new":      {"en": "＋  Add New",    "fr": "＋  Ajouter"},
    "btn_edit":         {"en": "✏  Edit",        "fr": "✏  Modifier"},
    "btn_delete":       {"en": "🗑  Del",         "fr": "🗑  Suppr."},
    "col_barcode":      {"en": "Barcode",         "fr": "Code-barres"},
    "col_name":         {"en": "Product Name",    "fr": "Nom du produit"},
    "col_generic":      {"en": "Generic Name",    "fr": "Dénomination commune"},
    "col_price":        {"en": "Price (DZD)",     "fr": "Prix (DZD)"},
    "col_stock":        {"en": "Stock",           "fr": "Stock"},
    "col_expiry":       {"en": "Expiry Date",     "fr": "Date d'expiration"},
    "col_actions":      {"en": "Actions",         "fr": "Actions"},
    "empty_medicines":  {"en": "🔬  No medicines found.\nUse 'Add New' to register your first product.",
                         "fr": "🔬  Aucun médicament trouvé.\nUtilisez 'Ajouter' pour enregistrer votre premier produit."},
    "confirm_delete_title": {"en": "Confirm Delete",    "fr": "Confirmer la suppression"},
    "confirm_delete_msg":   {"en": "Are you sure you want to delete:\n\n  {name}  ({barcode})?\n\nThis cannot be undone.",
                             "fr": "Voulez-vous vraiment supprimer :\n\n  {name}  ({barcode}) ?\n\nCette action est irréversible."},

    # ── Add / Edit Medicine Form ─────────────────────────────────────────
    "form_title_add":   {"en": "Add New Medicine",    "fr": "Ajouter un médicament"},
    "form_title_edit":  {"en": "Edit Medicine",       "fr": "Modifier le médicament"},
    "form_breadcrumb":  {"en": "Medicines  ›  New Entry", "fr": "Médicaments  ›  Nouvelle saisie"},
    "form_details":     {"en": "Medicine Details",    "fr": "Détails du médicament"},
    "btn_back":         {"en": "← Back",              "fr": "← Retour"},
    "btn_save":         {"en": "💾  Save Medicine",   "fr": "💾  Enregistrer"},
    "btn_update":       {"en": "💾  Update Medicine", "fr": "💾  Mettre à jour"},
    "btn_clear":        {"en": "↺  Clear Form",       "fr": "↺  Réinitialiser"},
    "lbl_barcode":      {"en": "Barcode / CIP",       "fr": "Code-barres / CIP"},
    "lbl_name":         {"en": "Medicine Name",       "fr": "Nom du médicament"},
    "lbl_generic":      {"en": "Generic Name (INN)",  "fr": "Dénomination commune (DCI)"},
    "lbl_manufacturer": {"en": "Manufacturer",        "fr": "Fabricant"},
    "lbl_category":     {"en": "Category",            "fr": "Catégorie"},
    "lbl_unit":         {"en": "Unit of Measure",     "fr": "Unité de mesure"},
    "lbl_purchase":     {"en": "Purchase Price (DZD)","fr": "Prix d'achat (DZD)"},
    "lbl_selling":      {"en": "Selling Price (DZD)", "fr": "Prix de vente (DZD)"},
    "lbl_qty":          {"en": "Stock Quantity",      "fr": "Quantité en stock"},
    "lbl_min_qty":      {"en": "Minimum Stock",       "fr": "Stock minimum"},
    "lbl_expiry":       {"en": "Expiry Date",         "fr": "Date d'expiration"},
    "lbl_location":     {"en": "Storage Location",    "fr": "Emplacement de stockage"},
    "lbl_notes":        {"en": "Notes / Posology",    "fr": "Notes / Posologie"},
    "lbl_prescription": {"en": "Requires Prescription","fr": "Médicament sur ordonnance"},
    "img_section":      {"en": "Medicine Image",      "fr": "Image du médicament"},
    "btn_browse_img":   {"en": "📂  Browse Image",    "fr": "📂  Parcourir l'image"},
    "btn_remove_img":   {"en": "✕  Remove Image",     "fr": "✕  Supprimer l'image"},
    "no_file":          {"en": "No file selected",    "fr": "Aucun fichier sélectionné"},
    "msg_saved":        {"en": "Medicine saved successfully!", "fr": "Médicament enregistré avec succès !"},
    "msg_updated":      {"en": "Medicine updated successfully!", "fr": "Médicament mis à jour avec succès !"},
    "msg_duplicate":    {"en": "Barcode already exists. Use Edit to modify it.",
                         "fr": "Ce code-barres existe déjà. Utilisez Modifier pour le changer."},
    "msg_save_error":   {"en": "Error: could not save.",     "fr": "Erreur : enregistrement impossible."},
    "msg_update_error": {"en": "Error: update failed.",      "fr": "Erreur : mise à jour impossible."},
    "msg_invalid_pq":   {"en": "Invalid price or quantity.", "fr": "Prix ou quantité invalide."},
    "msg_barcode_req":  {"en": "Barcode is required.",       "fr": "Le code-barres est obligatoire."},

    # ── Sales / POS ──────────────────────────────────────────────────────
    "sales_title":      {"en": "🛒  New Sale",          "fr": "🛒  Nouvelle vente"},
    "sales_subtitle":   {"en": "Scan or type a barcode to add items",
                         "fr": "Scannez ou saisissez un code-barres pour ajouter des articles"},
    "barcode_placeholder":{"en": "📷  Scan barcode or type manually…",
                           "fr": "📷  Scannez ou saisissez le code-barres…"},
    "btn_add_cart":     {"en": "＋  Add",               "fr": "＋  Ajouter"},
    "btn_clear_cart":   {"en": "🗑  Clear",              "fr": "🗑  Vider"},
    "btn_checkout":     {"en": "🖨  Checkout & Print",  "fr": "🖨  Payer & Imprimer"},
    "cart_empty":       {"en": "🛒  Your cart is empty.\nScan a barcode above to add medicines.",
                         "fr": "🛒  Votre panier est vide.\nScannez un code-barres pour ajouter des médicaments."},
    "col_item":         {"en": "Item",       "fr": "Article"},
    "col_qty":          {"en": "Qty",        "fr": "Qté"},
    "col_unit_price":   {"en": "Unit Price", "fr": "Prix unitaire"},
    "col_subtotal":     {"en": "Subtotal",   "fr": "Sous-total"},
    "col_remove":       {"en": "Remove",     "fr": "Retirer"},
    "items_in_cart":    {"en": "ITEMS IN CART", "fr": "ARTICLES"},
    "total_label":      {"en": "TOTAL",      "fr": "TOTAL"},
    "processing":       {"en": "Processing…","fr": "Traitement…"},
    "msg_not_found":    {"en": "Medicine not found!", "fr": "Médicament introuvable !"},
    "msg_added":        {"en": "Added: {name}",       "fr": "Ajouté : {name}"},
    "tx_success":       {"en": "Transaction Completed & Invoice Generated!",
                         "fr": "Transaction terminée et facture générée !"},
    "tx_success_title": {"en": "Success", "fr": "Succès"},

    # ── Alert List (Low Stock / Expiring) ────────────────────────────────
    "alert_low_title":    {"en": "⚠️  Low Stock Medicines",   "fr": "⚠️  Médicaments en stock faible"},
    "alert_low_sub":      {"en": "Items with quantity below the minimum threshold",
                           "fr": "Articles dont la quantité est inférieure au seuil minimum"},
    "alert_exp_title":    {"en": "📅  Expiring Soon",          "fr": "📅  Expire bientôt"},
    "alert_exp_sub":      {"en": "Medicines expiring within the next 30 days",
                           "fr": "Médicaments expirant dans les 30 prochains jours"},
    "alert_low_empty":    {"en": "✅  All medicines are well stocked!",
                           "fr": "✅  Tous les médicaments sont bien approvisionnés !"},
    "alert_exp_empty":    {"en": "✅  No medicines expiring in the next 30 days!",
                           "fr": "✅  Aucun médicament n'expire dans les 30 prochains jours !"},

    # ── Login ────────────────────────────────────────────────────────────
    "login_title":      {"en": "Welcome Back",        "fr": "Bon retour"},
    "login_sub":        {"en": "Sign in to your account", "fr": "Connectez-vous à votre compte"},
    "lbl_username":     {"en": "Username",            "fr": "Nom d'utilisateur"},
    "lbl_password":     {"en": "Password",            "fr": "Mot de passe"},
    "btn_login":        {"en": "Sign In",             "fr": "Se connecter"},
    "msg_invalid_login":{"en": "Invalid login",       "fr": "Identifiants incorrects"},

    # ── Generic shared ───────────────────────────────────────────────────
    "btn_back_arrow":   {"en": "⬅",  "fr": "⬅"},
    "status_updated":   {"en": "Last updated just now", "fr": "Mis à jour à l'instant"},
    "medicines_count":  {"en": "{n} medicine",           "fr": "{n} médicament"},
    "medicines_count_pl":{"en": "{n} medicines",         "fr": "{n} médicaments"},
    "low_stock_badge":  {"en": "⚠ {n} low stock",       "fr": "⚠ {n} stock faible"},
}


def t(key: str, lang: str = "en") -> str:
    """
    Look up a UI string by key and language code.

    Parameters
    ----------
    key  : str   Key from LOCALIZATION (e.g. "nav_dashboard")
    lang : str   Language code — "en" or "fr"  (default "en")

    Returns
    -------
    str  The translated string, or the key itself if not found.
    """
    entry = LOCALIZATION.get(key)
    if entry is None:
        return key                        # safe fallback — always returns something
    return entry.get(lang) or entry.get("en") or key