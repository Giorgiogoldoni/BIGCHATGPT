# Predictor 20 sedute — primo audit multi-ETF

**Run GitHub Actions:** [49276960723](https://github.com/Giorgiogoldoni/BIGCHATGPT/actions/runs/49276960723)  
**Commit testato:** `ee71564339e2b634c489301ba013a5773f3b9dc9`  
**Esito:** 12 job su 12 completati con successo; test automatici superati; 12 artifact JSON prodotti.  
**Periodo:** 13/12/2021–11/12/2026, 1.255 barre per ETF.  
**Orizzonte:** 20 sedute; 1.021–1.026 previsioni per modello/ETF, 51–52 osservazioni non sovrapposte, selezionate su una griglia fissa di 20 sedute.

## Universo

| Categoria | Ticker |
|---|---|
| Globale | ACWI |
| USA | SPY |
| Europa | VGK |
| Cina | MCHI |
| India | INDA |
| Giappone | EWJ |
| Emergenti | VWO |
| Tecnologia | XLK |
| Finanziari | XLF |
| Energia | XLE |
| Clean energy | ICLN |
| Solare | TAN |

## Risultato aggregato

Medie aritmetiche sui 12 ETF; MAE espresso in punti percentuali di rendimento a 20 sedute.

| Modello | MAE modello | MAE media storica | MAE forecast zero | Accuratezza direzionale | Media storica | Sempre positivo |
|---|---:|---:|---:|---:|---:|---:|
| Momentum | 4,440% | 4,399% | 4,343% | 52,60% | 53,95% | 58,54% |
| KAMA + Donchian | 4,407% | 4,359% | 4,312% | 53,00% | 54,28% | 58,34% |
| Combinato | 4,411% | 4,359% | 4,312% | 52,88% | 54,28% | 58,34% |

Conteggio ETF sui 12 testati:
- Momentum: MAE migliore della media storica in 1/12 e del forecast zero in 2/12.
- KAMA + Donchian: MAE migliore della media storica in 2/12 e del forecast zero in 3/12.
- Combinato: MAE migliore della media storica in 1/12 e del forecast zero in 3/12.
- Nessun modello supera in modo convincente la baseline direzionale sempre positiva: ciascuno la batte solo in 2/12 ETF.

## Controllo non-overlap su griglia fissa\n\nLa seconda esecuzione seleziona le date tramite indice di seduta modulo 20, anziché prendere semplicemente ogni ventesima riga disponibile. Accuratezza direzionale media sul campione non sovrapposto: momentum 53,59% (media storica 53,27%); KAMA + Donchian 53,59% (media storica 53,10%); combinato 53,10% (media storica 53,10%). Il miglioramento rispetto alla media storica è minimo e non cambia la decisione.\n\n## Lettura

**Esito negativo per la promozione del predictor.** Il trend KAMA + Donchian è il meno debole in media, ma il suo MAE resta peggiore sia della media storica mobile sia del rendimento zero. L'accuratezza direzionale media è inferiore alla baseline sempre positiva, che beneficia del drift rialzista dei mercati azionari.

Il campione non sovrapposto contiene soltanto 52 osservazioni per ETF: le percentuali su questo sottoinsieme sono quindi molto instabili e non ribaltano il risultato aggregato.

## Decisione

1. Non integrare il predictor nei grafici BIGCHATGPT e non usarlo per segnali BUY/SELL.
2. Conservare il motore come laboratorio indipendente.
3. Prima di ulteriori conclusioni, estendere il campione a più ETF per categoria e a regimi di mercato differenti, e correggere la selezione del campione non sovrapposto affinché sia ancorata a una griglia temporale fissa.
4. Considerare una nuova famiglia di modelli solo dopo aver verificato che migliori out-of-sample le baseline semplici su più categorie, non solo su singoli ETF.

I risultati sono diagnostici e non costituiscono indicazioni d'investimento.
