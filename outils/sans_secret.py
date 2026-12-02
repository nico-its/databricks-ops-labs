"""Masquage de secrets (porté d'un dépôt modèle interne, ADR 0002) : `sans_secret(x)` garde la structure.

Ajouts Databricks : hôtes `*.cloud.databricks.com`, jetons `dapi…`/`dose…`, UUID (tirets ou
soulignés : noms de schéma de service principal).
"""
import re

# Fragments cherchés dans le nom réduit à [a-z0-9] (privateKey, tls.key -> privatekey, tlskey).
FRAGMENTS_SECRETS = ("password", "passwd", "pwd", "passphrase", "secret", "token", "credential",
                     "kubeconfig", "key", "authorization", "cookie", "bearer", "jwt", "dsn",
                     "connectionstring", "signature", "motdepasse", "mdp", "idrsa", "dockerconfig",
                     "htpasswd")
# Mots courts secrets seulement entiers (`DB_PASS`, `basicAuth`, pas `passed` ni `design`).
NOMS_SECRETS = {"pass", "auth", "sig", "otp"}
# `nom=valeur` en début de texte, après un blanc ou un séparateur. Borne {1,256} : coût linéaire.
# La valeur garde les `=` : `--from-literal=password=x` est relu nom par nom (_param).
PARAM = re.compile(r"(?:^|(?<=[\s?&;,]))([^=&\s#?;,]{1,256})=([^&\s;,?]*)")
# `nom: valeur` (YAML, en-têtes, JSON) ; le nom seul est cherché, la valeur lue si le nom est secret.
DEUX_POINTS = re.compile(r"(?<![\w.-])([\"']?)([\w.-]{1,256})\1[ \t]*:[ \t]*")
VALEUR = re.compile(r"\"[^\"\n]*\"|'[^'\n]*'|[^,}\n]*")
BEARER = re.compile(r"\b(bearer)\s+[^\s,;]+", re.I)
PEM_DEBUT = re.compile(r"-----BEGIN [A-Z ]{0,40}PRIVATE KEY[A-Z ]{0,10}-----")
# Début de jeton non précédé de [\w-] : chaque segment n'est parcouru qu'une fois.
JWT = re.compile(r"(?<![\w-])eyJ[\w-]*\.[\w-]+\.[\w-]*")
# Jetons nus à préfixe connu : AWS, GitHub, Slack, clés d'API `sk-`.
PREFIXES = re.compile(r"\b(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{20,255}"
                      r"|xox[abpr]-[\w-]{10,255}|sk-[\w-]{20,255})\b")
# Identifiants Databricks. dose : au moins 8 hex, pour ne pas toucher le mot « dose ».
# Hôte : jusqu'à 5 étiquettes (bornes : coût linéaire), majuscules admises.
DATABRICKS = re.compile(r"(?<![A-Za-z0-9])dapi[0-9a-f]{32}|(?<![A-Za-z0-9])dose[0-9a-f]{8,}"
                        r"|(?<![\w-])(?:[a-z0-9-]{1,63}\.){1,5}cloud\.databricks\.com\b", re.I)
UUID = re.compile(r"(?<![0-9a-fA-F])[0-9a-fA-F]{8}([-_])[0-9a-fA-F]{4}\1[0-9a-fA-F]{4}\1"
                  r"[0-9a-fA-F]{4}\1[0-9a-fA-F]{12}(?![0-9a-fA-F])")


def _masquer_url(m: re.Match) -> str:
    """De `://` au dernier `@` du mot : `@` de chemin masqué aussi (sûr plutôt que précis)."""
    mot = m.group()
    i, j = mot.find("://"), mot.rfind("@")
    return mot if i < 0 or j < i + 3 else mot[:i + 3] + "***" + mot[j:]


def _masquer_pem(x: str) -> str:
    """Corps de clé privée masqué jusqu'au `-----END` suivant, ou jusqu'à la fin ; linéaire."""
    morceaux, pos = [], 0
    while m := PEM_DEBUT.search(x, pos):
        fin = x.find("-----END", m.end())
        morceaux.append(x[pos:m.end()] + "***")
        pos = len(x) if fin < 0 else fin
    return "".join(morceaux) + x[pos:]


def _param(m: re.Match) -> str:
    noms = [m[1]] + m[2].split("=")[:-1]
    for k, nom in enumerate(noms):
        if _secrete(nom):
            return "=".join(noms[:k + 1]) + "=***"
    return m[0]


def _masquer_deux_points(x: str) -> str:
    morceaux, pos = [], 0
    while m := DEUX_POINTS.search(x, pos):
        morceaux.append(x[pos:m.end()])
        pos = m.end()
        if _secrete(m[2]):
            v = VALEUR.match(x, pos)[0]
            guillemet = v[0] if len(v) > 1 and v[0] in "\"'" else ""
            morceaux.append(guillemet + "***" + guillemet)
            pos += len(v)
    return "".join(morceaux) + x[pos:]


def _secrete(nom: str) -> bool:
    mots = re.split(r"[^a-z0-9]+", re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", nom).lower())
    reduit = "".join(mots)
    return any(m in NOMS_SECRETS for m in mots) or any(f in reduit for f in FRAGMENTS_SECRETS)


def sans_secret(x):
    """Copie de `x` sans secret, à tout niveau (dict, list, tuple rendu en list, str).

    - clé de nom secret (fragment de FRAGMENTS_SECRETS ou mot de NOMS_SECRETS) : retirée
      (aussi `tokenCount`, voulu) ; le nom exact `key` (paire nom/valeur) est gardé ;
    - paire `{"name"|"key": <nom secret>, "value": v}` (casse ignorée) : chaque `value` vaut "***" ;
    - objet `kind: Secret` : toutes les valeurs de `data` et `stringData` valent "***" ;
    - chaîne : corps de clé privée, JWT nu, jetons à préfixe connu, identifiants d'URL,
      `nom_secret=valeur`, `nom_secret: valeur` et `Bearer <jeton>` remplacés par ***.
    Limites : JSON encodé dans une chaîne analysé seulement par motif ; bytes et set non parcourus.
    """
    if isinstance(x, dict):
        d = {k: sans_secret(v) for k, v in x.items()
             if not (isinstance(k, str) and k.lower() != "key" and _secrete(k))}
        cles = {k.lower(): k for k in x if isinstance(k, str)}
        noms = [x[cles[c]] for c in ("name", "key") if c in cles]
        if any(isinstance(n, str) and _secrete(n) for n in noms):
            d.update({k: "***" for k in x if isinstance(k, str) and k.lower() == "value"})
        if x.get("kind") == "Secret":
            d.update({c: {k: "***" for k in d[c]} for c in ("data", "stringData")
                      if isinstance(d.get(c), dict)})
        return d
    if isinstance(x, (list, tuple)):
        return [sans_secret(v) for v in x]
    if isinstance(x, str):
        x = UUID.sub("***", DATABRICKS.sub("***", PREFIXES.sub("***", JWT.sub("***", _masquer_pem(x)))))
        x = re.sub(r"\S+", _masquer_url, x)
        x = _masquer_deux_points(PARAM.sub(_param, x))
        return BEARER.sub(r"\1 ***", x)
    return x


