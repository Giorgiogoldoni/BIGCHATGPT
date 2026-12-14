# Predictor 20 sedute — audit esteso sull'universo BIGCHATGPT

**Run GitHub Actions:** [49282229821](https://github.com/Giorgiogoldoni/BIGCHATGPT/actions/runs/49282229821)  
**Esito workflow:** 20/20 job verdi, inclusi test di causalità e aggregazione.  
**Snapshot fonte universo:** 12/12/2026.

## 1. Universo e selezione

Il file sorgente `core/data/tickers_universe.json` contiene 3.922 strumenti. È stata riprodotta la selezione del motore BIGCHATGPT: quotazioni .MI e iShares .DE, deduplicate per ISIN.

Dopo il filtro per ETF azionari non a leva, escludendo ETP/strumenti cripto e prodotti short/inversi, risultano 1.772 strumenti eleggibili nel perimetro di riferimento. Da questo insieme è stato fissato **prima del test** un campione bilanciato di 87 ETF in 19 categorie:
- 7 geografiche: globale, USA, Europa, Cina, India, Giappone, emergenti;
- 5 settoriali: tecnologia, healthcare, finanziari, energia, semiconduttori;
- 7 tematiche: AI/robotica, cybersecurity, clean energy, solare, difesa, nucleare, acqua.

Elenco ticker, ISIN e denominazioni: `predictor_20d_universe.json`.

## 2. Copertura effettiva

**77 ETF su 87** hanno superato il requisito minimo di storico; 10 sono stati esclusi automaticamente per avere meno di 398 barre giornaliere. Non sono stati sostituiti dopo aver visto i risultati.

| Categoria | Validi / richiesti |
|---|---:|
| Globale | 4/5 |
| USA | 4/5 |
| Europa | 5/5 |
| Cina | 5/5 |
| India | 2/5 |
| Giappone | 5/5 |
| Emergenti | 5/5 |
| Tecnologia | 3/4 |
| Healthcare | 4/4 |
| Finanziari | 4/4 |
| Energia | 4/4 |
| Semiconduttori | 4/4 |
| AI e robotica | 5/5 |
| Cybersecurity | 5/5 |
| Clean energy | 5/5 |
| Solare | 2/2 |
| Difesa | 4/5 |
| Nucleare | 3/5 |
| Acqua | 4/5 |

Le categorie India, solare e nucleare hanno copertura limitata e vanno interpretate con cautela.

Ticker esclusi per storico insufficiente: H2O.MI, NATE.MI, WPEE.MI, INDIA.MI, EPI.MI, NDIA.MI, NUKZ.MI, RCTR.MI, USIT.MI, AQUIL.MI.

## 3. Metodo

- Yahoo Finance, OHLC adjusted, periodo richiesto 5 anni.
- Orizzonte previsivo: 20 sedute.
- Tre modelli: Momentum; Trend (KAMA + Donchian); Combinato.
- Walk-forward causale: al giorno t sono usati solo target già maturati (j+20 <= t), finestra mobile di 756 sedute e almeno 126 campioni.
- Baseline: rendimento zero, media storica mobile e previsione direzionale sempre positiva.
- Metriche sovrapposte e campione non sovrapposto selezionato su griglia fissa di 20 sedute.
- Regimi causali: rialzista se prezzo sopra SMA200 e rendimento 60 sedute positivo; ribassista se sotto SMA200 e rendimento 60 sedute negativo; laterale negli altri casi.
- Le medie complessive sono non ponderate per ETF: ogni strumento conta allo stesso modo.

## 4. Risultati complessivi

MAE espresso in punti percentuali del rendimento a 20 sedute.

| Modello | MAE modello | MAE media storica | MAE zero | Accuratezza direzionale | Baseline sempre positiva |
|---|---:|---:|---:|---:|---:|
| Momentum | 4,6868 | 4,5813 | 4,5185 | 54,79% | 58,14% |
| KAMA + Donchian | 4,6661 | 4,5773 | 4,5118 | 54,73% | 58,01% |
| Combinato | 4,6678 | 4,5773 | 4,5118 | 54,85% | 58,01% |

Conteggio ETF:
- Momentum: MAE migliore della media storica in 18/77, migliore del forecast zero in 22/77.
- KAMA + Donchian: 17/77 e 25/77.
- Combinato: 13/77 e 25/77.
- Accuratezza direzionale superiore alla baseline sempre positiva: solo 11/77 per Momentum, 9/77 per Trend e 11/77 per Combinato.

**Conclusione complessiva: nessun modello dimostra un vantaggio robusto.** Tutti e tre hanno MAE medio peggiore sia della media storica mobile sia del forecast zero e accuratezza inferiore alla baseline sempre positiva.

## 5. Risultati Trend per categoria

| Categoria | ETF | MAE modello | MAE media storica | MAE zero | Accuratezza | Sempre positivo |
|---|---:|---:|---:|---:|---:|---:|
| Globale | 4 | 2,7274 | 2,7030 | 2,8933 | 66,38% | 69,81% |
| USA | 4 | 2,7206 | 2,6875 | 2,8691 | 64,03% | 70,55% |
| Europa | 5 | 2,9376 | 2,8765 | 2,9176 | 57,16% | 62,82% |
| Cina | 5 | 4,8152 | 4,7699 | 4,6186 | 45,84% | 44,94% |
| India | 2 | 3,3486 | 3,3373 | 3,2576 | 49,42% | 52,32% |
| Giappone | 5 | 2,9928 | 3,0638 | 3,2230 | 60,73% | 66,11% |
| Emergenti | 5 | 3,3113 | 3,2713 | 3,2329 | 54,72% | 59,06% |
| Tecnologia | 3 | 3,9385 | 3,8882 | 3,8938 | 60,12% | 63,87% |
| Healthcare | 4 | 3,2217 | 3,1566 | 3,1336 | 49,31% | 55,60% |
| Finanziari | 4 | 3,2277 | 3,2164 | 3,2451 | 58,83% | 64,90% |
| Energia | 4 | 4,4434 | 4,3781 | 4,3338 | 50,01% | 57,40% |
| Semiconduttori | 4 | 9,3023 | 8,3453 | 8,4664 | 59,76% | 63,10% |
| AI e robotica | 5 | 5,9602 | 5,8476 | 5,7814 | 55,31% | 58,91% |
| Cybersecurity | 5 | 6,3634 | 6,2275 | 6,1964 | 53,71% | 55,67% |
| Clean energy | 5 | 5,4511 | 5,4318 | 5,1941 | 49,42% | 49,38% |
| Solare | 2 | 7,1111 | 7,0854 | 6,9829 | 49,28% | 40,79% |
| Difesa | 4 | 5,5151 | 5,5450 | 5,2176 | 54,38% | 52,68% |
| Nucleare | 3 | 10,3185 | 10,1971 | 8,9781 | 41,11% | 44,31% |
| Acqua | 4 | 2,9515 | 2,9455 | 2,9649 | 54,43% | 58,86% |

Il Giappone è il caso più interessante sul MAE: il Trend batte sia la media storica sia il forecast zero, ma non supera la baseline direzionale sempre positiva. Non è quindi una conferma di capacità di previsione della direzione.

La Cina e il solare mostrano accuratezza superiore alla baseline sempre positiva, ma il MAE resta peggiore dei riferimenti semplici. La categoria difesa ha un piccolo vantaggio direzionale medio, ma non supera il forecast zero in MAE.

## 6. Regimi di mercato

| Regime | Modello | MAE modello | MAE media storica | MAE zero | Accuratezza | Sempre positivo |
|---|---|---:|---:|---:|---:|---:|
| Rialzista | Trend | 4,4823 | 4,3618 | 4,2836 | 54,18% | 57,70% |
| Ribassista | Trend | 5,9190 | 5,9117 | 5,8855 | 57,20% | 65,71% |
| Laterale | Trend | 4,7750 | 4,7622 | 4,7047 | 54,33% | 58,47% |
| Rialzista | Momentum | 4,4971 | 4,3542 | 4,2813 | 53,80% | 57,78% |
| Ribassista | Momentum | 5,8981 | 5,9409 | 5,9043 | 58,47% | 65,98% |
| Laterale | Momentum | 4,8099 | 4,7743 | 4,7166 | 54,92% | 58,69% |
| Rialzista | Combinato | 4,4828 | 4,3618 | 4,2836 | 54,00% | 57,70% |
| Ribassista | Combinato | 5,9084 | 5,9117 | 5,8855 | 57,99% | 65,71% |
| Laterale | Combinato | 4,7865 | 4,7622 | 4,7047 | 54,94% | 58,47% |

Nessun modello batte il forecast zero sul MAE in un regime. Nel regime ribassista il Momentum e il Combinato si avvicinano alla media storica, ma restano inferiori alla baseline direzionale sempre positiva.

## 7. Decisione

1. **Non integrare il predictor nei grafici BIGCHATGPT e non usarlo per segnali BUY/SELL.**
2. Mantenere il laboratorio separato dalla logica operativa.
3. Il Giappone e alcuni singoli ETF meritano una verifica mirata, ma solo con un nuovo periodo out-of-sample e senza scegliere retroattivamente gli strumenti migliori.
4. Ampliare la copertura India e le categorie con pochi ETF storici prima di formulare conclusioni specifiche.
5. Se si prosegue, il prossimo test deve separare addestramento, validazione e test finale cronologici, così da ridurre il rischio di sovra-adattamento.

I risultati sono descrittivi e diagnostici; le osservazioni a 20 sedute sovrapposte non sono indipendenti. Nessuna previsione costituisce un segnale d'investimento.
