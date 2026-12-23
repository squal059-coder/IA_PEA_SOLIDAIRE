PEA_LIST_REVIEWED = "décembre 2026"

PEA_NOTICE = (
    f"Liste indicative établie en {PEA_LIST_REVIEWED} à partir des documentations des émetteurs. "
    "L'éligibilité au PEA peut évoluer : vérifiez toujours le DIC/KID de l'émetteur avant d'investir."
)

PEA_ETFS = {
    "CW8.PA": {"nom": "Amundi MSCI World Swap UCITS ETF EUR Acc", "isin": "FR0010756098", "indice": "MSCI World", "zone": "Monde"},
    "EWLD.PA": {"nom": "Amundi MSCI World Swap UCITS ETF EUR Dist", "isin": "FR0011869353", "indice": "MSCI World", "zone": "Monde"},
    "WPEA.PA": {"nom": "iShares MSCI World Swap PEA UCITS ETF", "isin": "IE0002XZSHO1", "indice": "MSCI World", "zone": "Monde"},
    "DCAM.PA": {"nom": "Amundi PEA Monde (MSCI World) UCITS ETF", "isin": "FR001400U5Q4", "indice": "MSCI World", "zone": "Monde"},
    "PSP5.PA": {"nom": "Amundi PEA S&P 500 UCITS ETF Acc", "isin": "FR0011871128", "indice": "S&P 500", "zone": "États-Unis"},
    "ESE.PA": {"nom": "BNP Paribas Easy S&P 500 UCITS ETF EUR C", "isin": "FR0011550185", "indice": "S&P 500", "zone": "États-Unis"},
    "PUST.PA": {"nom": "Amundi PEA Nasdaq-100 UCITS ETF Acc", "isin": "FR0011871110", "indice": "Nasdaq-100", "zone": "États-Unis"},
    "PAEEM.PA": {"nom": "Amundi PEA Émergent (MSCI Emerging) ESG Transition UCITS ETF Acc", "isin": "FR0013412020", "indice": "MSCI Emerging Markets (ESG)", "zone": "Émergents"},
    "C40.PA": {"nom": "Amundi CAC 40 ESG UCITS ETF DR Acc", "isin": "FR0007052782", "indice": "CAC 40 ESG", "zone": "France"},
    "CAC.PA": {"nom": "Amundi CAC 40 UCITS ETF Dist", "isin": "LU1681046931", "indice": "CAC 40", "zone": "France"},
    "ETZ.PA": {"nom": "BNP Paribas Easy Stoxx Europe 600 UCITS ETF", "isin": "FR0011550193", "indice": "Stoxx Europe 600", "zone": "Europe"},
    "MEUD.PA": {"nom": "Amundi Core Stoxx Europe 600 UCITS ETF Acc", "isin": "LU0908500753", "indice": "Stoxx Europe 600", "zone": "Europe"},
}

DEFAULT_WATCHLIST = ["CW8.PA", "EWLD.PA", "PSP5.PA", "PAEEM.PA", "PUST.PA", "C40.PA"]

EU_EXCHANGES = {"PAR", "AMS", "BRU", "LIS", "MIL", "MCE", "GER", "FRA", "ETR", "VIE", "HEL", "STO", "CPH", "OSL", "DUB", "ATH"}


def pea_status(symbol, quote_type, exchange):
    if symbol in PEA_ETFS:
        return "Éligible (liste indicative)"
    if quote_type == "ETF":
        return "Non vérifié — consulter le DIC"
    if exchange in EU_EXCHANGES:
        return "À vérifier (siège UE/EEE requis)"
    return "Probablement non éligible (hors UE/EEE)"
