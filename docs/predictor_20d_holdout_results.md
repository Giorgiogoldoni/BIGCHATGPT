# Validazione cronologica predictor 20 sedute — Giappone e RNRG

Data esecuzione: 14/12/2026  
Workflow: [49284361295](https://github.com/Giorgiogoldoni/BIGCHATGPT/actions/runs/49284361295)  
Branch: `audit/predictor-20-sedute`

## Disegno

- Partizione cronologica per singolo ETF: 60% sviluppo, 20% validazione, 20% test finale.
- Modelli congelati rispetto all'audit precedente: Momentum, Trend (KAMA + Donchian), Combinato.
- Nessun tuning dei parametri né selezione del modello sulla base di validation/test.
- Walk-forward causale: per una previsione alla data t sono utilizzabili solo target a 20 sedute già maturati (j+20 <= t), finestra 756 sedute, minimo 126 campioni.
- Confronti: MAE del modello, MAE della media storica mobile, MAE forecast zero; accuratezza direzionale contro la baseline sempre positiva.
- Sono riportati anche i risultati non sovrapposti (un punto ogni 20 sedute).

**Avvertenza sulla selezione:** il gruppo Giappone e RNRG è stato scelto per approfondimento dopo aver visto i risultati esplorativi precedenti. Quindi la partizione temporale è fuori campione rispetto alla data, ma questo non è un test confermativo indipendente dalla selezione degli strumenti. I risultati servono a formulare ipotesi, non a promuovere il modello.

## Esito workflow

- 5 job completati con successo.
- JAPAN.MI escluso: Yahoo ha restituito 568 barre, sotto la soglia minima di 800 prevista per mantenere una porzione finale abbastanza ampia. Non è un errore del codice di previsione.
- 4 ETF Giappone valutabili: JPN.MI, IJPN.MI, HMJD.MI, VJPN.MI.
- 1 ETF tematico valutabile: RNRG.MI.

## Giappone — test finale, modello Trend

| ETF | Periodo test | N | N non sovrapposto | MAE modello | MAE media storica | MAE zero | Accuratezza modello | Baseline sempre positiva |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| JPN.MI | 23/02/2023–14/12/2026 | 943 | 47 | 2,8489 | 2,9282 | 3,0946 | 60,13% | 66,28% |
| IJPN.MI | 23/02/2023–14/12/2026 | 943 | 47 | 3,0638 | 3,1360 | 3,2937 | 60,02% | 64,90% |
| HMJD.MI | 23/01/2025–14/12/2026 | 459 | 23 | 3,4455 | 3,5036 | 3,7229 | 59,69% | 62,75% |
| VJPN.MI | 15/05/2025–14/12/2026 | 382 | 19 | 2,9636 | 3,0185 | 3,3272 | 66,75% | 68,85% |
| **Media ETF** | — | — | — | **3,0805** | **3,1466** | **3,3596** | **61,65%** | **65,70%** |

Lettura: il Trend migliora il MAE medio di circa 0,28 punti percentuali rispetto al forecast zero e di 0,07 rispetto alla media storica. Però la direzione resta sotto la baseline sempre positiva in tutti e quattro gli ETF. Il vantaggio è quindi nella stima dell'ampiezza, non nella capacità di anticipare il segno del rendimento.

## RNRG.MI — test finale

Periodo test: 10/12/2025–11/12/2026; 234 osservazioni sovrapposte, soltanto 12 non sovrapposte.

| Modello | MAE modello | MAE media storica | MAE zero | Accuratezza | Baseline sempre positiva |
|---|---:|---:|---:|---:|---:|
| Momentum | 3,5533 | 3,7929 | 3,6195 | 60,26% | 46,15% |
| Trend | 3,5142 | 3,7929 | 3,6195 | 64,96% | 46,15% |
| Combinato | 3,5169 | 3,7929 | 3,6195 | 64,10% | 46,15% |

Il risultato test di RNRG è apparentemente positivo, ma la validation era nettamente negativa: Trend 36,22% di accuratezza contro 64,17% della baseline sempre positiva e MAE 3,8897 contro 3,6287 del forecast zero. Il campione non sovrapposto del test è di appena 12 punti. Inoltre RNRG era già stato notato nel test esplorativo precedente: rischio elevato di selezione ex post.

## Decisione

1. **Nessuna integrazione** in grafici BIGCHATGPT o segnali BUY/SELL.
2. Il Giappone merita un ulteriore test più ampio e pre-registrato: il vantaggio sul MAE è coerente nei quattro ETF, ma non c'è vantaggio direzionale.
3. RNRG resta un caso esplorativo, non promosso.
4. Per una verifica realmente indipendente occorre fissare prima universo e regole su un insieme più ampio, senza selezionare categorie o ticker sulla base del precedente audit, e poi valutare un periodo futuro non ancora osservato.

Tutti i valori MAE sono punti percentuali di errore assoluto sul rendimento a 20 sedute. Le osservazioni sovrapposte non sono indipendenti; per questo i numeri non sovrapposti sono indicati separatamente.
