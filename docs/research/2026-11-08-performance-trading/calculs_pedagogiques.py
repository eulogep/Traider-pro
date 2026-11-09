"""Exemples arithmétiques fictifs, PAS des backtests ni prévisions.
Exécuter avec Python standard ; ne contacte aucun marché, ne modifie aucun fichier.
R = unité de risque arbitraire, fixée pour chaque exemple.
"""
from decimal import Decimal as D
import json


def case(name, p, gain, loss, cost):
    p, gain, loss, cost = map(D, (p, gain, loss, cost))
    expectancy = p * gain - (1 - p) * loss - cost
    breakeven = (loss + cost) / (gain + loss)
    return {
        'example': name,
        'fictional': True,
        'win_rate': str(p),
        'gross_average_win_R': str(gain),
        'gross_average_loss_R': str(loss),
        'cost_per_trade_R': str(cost),
        'net_expectancy_R': str(expectancy),
        'breakeven_win_rate': str(breakeven),
    }


def main():
    examples = [
        case('90 % gagnants, grosse perte occasionnelle', '0.90', '1', '12', '0.05'),
        case('40 % gagnants, gains plus grands que pertes', '0.40', '2', '1', '0.05'),
        case('SL 2 ATR et TP 3 ATR, approximation sans autre sortie', '0.40', '1.5', '1', '0'),
        case('Même approximation avec coût fictif de 0.05 R', '0.40', '1.5', '1', '0.05'),
    ]
    assert D(examples[0]['net_expectancy_R']) == D('-0.35')
    assert D(examples[1]['net_expectancy_R']) == D('0.15')
    assert D(examples[2]['breakeven_win_rate']) == D('0.4')
    assert D(examples[3]['breakeven_win_rate']) == D('0.42')
    print(json.dumps({'notice': 'ARITHMÉTIQUE FICTIVE. Aucun résultat du bot.',
                      'formula': 'E_net = p*gain - (1-p)*loss - cost',
                      'examples': examples, 'assertions': '4 passed'},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
