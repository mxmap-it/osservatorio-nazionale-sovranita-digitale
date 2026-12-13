# Snapshot settimanali dei dati

Ogni domenica il progetto pubblica uno snapshot **completo** dei suoi dati, prove comprese: chiunque può scaricarlo e
rifare tutto sul proprio server (decisione di Fabio, 13/12/2026). Tutto ciò che è pubblico, senza pulizie salvo l'eventuale IP della linea di casa. Restano fuori, perché non sono dati pubblici: i messaggi della comunità Telegram (dati personali), il database di GoatCounter (conteggi sotto la soglia di 5 e account), la cache dei commit dei repo privati, i segreti.
Lo snapshot si fa con `tools/release/snapshot.py`, la configurazione è `pipeline/snapshot.json`.
`pubblicazione/git/` contiene il repository completo come bundle git (storia compresa), `pubblicazione/sito/` il sito costruito con Hugo; `data/`, `static/` e `progetti/` sono anche in chiaro, per chi non usa git. Come rifare tutto da zero: [CLAUDE.md §0](CLAUDE.md).

## Replica dell'ultima settimana

```
curl -fsSLO https://visibilita.51-158-36-151.sslip.io/snapshots/osservatorio/replica.sh
bash replica.sh https://visibilita.51-158-36-151.sslip.io/snapshots/osservatorio 2026-W50 ./osservatorio
```

Lo script scarica il manifest e i pacchetti, verifica lo sha256 di ognuno ed estrae i file al loro posto; si può
interrompere e riprendere. Servono curl, sha256sum, zstd, tar e python3.

## Settimane disponibili

| settimana | creato | dimensione | pacchetti | commit del codice | file |
|---|---|---:|---:|---|---|
| 2026-W50 | 2026-12-13 | 0.08 GB | 15 | `a0e00897ae` | [manifest](https://visibilita.51-158-36-151.sslip.io/snapshots/osservatorio/2026-W50/manifest.json) · [replica](https://visibilita.51-158-36-151.sslip.io/snapshots/osservatorio/2026-W50/REPLICA.md) |

Si tengono le ultime settimane; i pacchetti che non cambiano sono condivisi, quindi una settimana nuova occupa solo
quello che è cambiato.
