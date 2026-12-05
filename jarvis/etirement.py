"""Ralenti doux d'un moment calme de la prise (Lucas écoute) pour laisser à Claude le temps de dire sa 1re réplique.
La fenêtre [S0, S1] (secondes de la timeline T) est étirée en [S0, S1 + EXTRA] : images fondues deux à deux, ambiance sonore prolongée.
st(t) : temps T d'origine -> temps T après étirement (les coupes se calculent ensuite sur ce temps)."""
FPS = 30
S0, S1, EXTRA = 20.0, 21.8, 2.2
F0, F1, FX = round(S0 * FPS), round(S1 * FPS), round(EXTRA * FPS)      # images : début, fin, images ajoutées


def st(t):
    if t <= S0: return t
    if t >= S1: return t + EXTRA
    return S0 + (t - S0) * (S1 - S0 + EXTRA) / (S1 - S0)
