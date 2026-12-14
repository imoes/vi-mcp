# Bericht: Recherche, symbolische Regression und clingo bei zwei Fragen (28.11.2026)

Verfasst vom Koordinator. Alle Zahlen wurden nachgezählt; wo nur eine Session berichtet, steht „laut Session“.
Was nicht gemessen ist, heißt Hypothese.

## 1. Die zwei Fragen

1. **Lassen sich die trainierten Gewichte der VI retten, sodass sie wirken?** Gemeint ist der Hinweis-Router, die gelernte
   Rangfolge der Hinweise vor jeder Aktion. Gesucht waren auch Wege ohne Training.
2. **Warum ist L1S2 gescheitert?** L1S2 ist ein kleines, von Grund auf trainiertes Modell mit 4,8 Mio. Parametern, das in einer
   Schleife mit clingo Regeln vorschlägt und nach Gegenbeispielen repariert. Das Gate verlangte 10 % gelöste Aufgaben,
   erreicht wurden 23 von 236 (9,75 %).

## 2. Vorgehen

1. **Websuche im HyDE-Stil.** Gesucht wurde mit Texten, die wie die gesuchte Antwort klingen (Gao et al., ACL 2023,
   arXiv 2212.10496), und zwar in der VI (semantische Suche) und im Web.
2. **Funde als VI-Objekte.** Jeder Lösungsweg ist ein Objekt mit maschinenlesbaren Hashtags: Komponente, nötiges Label,
   Training ja/nein, Status, Beleg. Insgesamt 9 Objekte unter `topic:weight-rescue`, dazu ein Code-Fakt.
3. **Plan als clingo-Regelsatz über diese Objekte** (`vi_logic`, Regelsätze `weight-rescue-plan` und `weight-rescue-plan-v2`).
   Die Regeln leiten ab, welche Wege zulässig sind, in welcher Reihenfolge sie kommen und welche Pflichten offen sind. Offene
   Pflichten erscheinen als `violation(...)` und bilden so die Aufgabenliste.
4. **Messen statt vermuten.** Jede Ableitung wurde einer Session als Messauftrag gegeben, die Ergebnisse habe ich nachgezählt.
5. **Symbolische Regression** war für zwei Stellen vorgesehen: eine Formel über Hinweis-Merkmale (Router) und eine
   symbolische Regelsuche statt des Modells (L1).

## 3. Was herauskam

### 3a. Hinweis-Router

| Ableitung des clingo-Plans | Messung danach | Passt? |
|---|---|---|
| Der heutige Router ist ausgeschlossen: sein Label „Aktion ok“ trägt kein Hinweissignal | Zufälliges Zurückhalten +0,4 Punkte [−4,2; +5,8]; trainingsfreie Ranker schlagen die geloggte Reihenfolge nicht | ja |
| Schritt 1 ohne Training: Reranker, HyDE | Reranker −0,100 [−0,242; +0,041], feste Regel −0,026 [−0,069; +0,006], beide nach Vorabplan nicht besser (Z7e, 58 gemischte Aktionen) | gemessen: kein Gewinn |
| Schritt 2 erst nach Messung des Signals im Label „als benutzt erklärt“ | Zu wenig Daten: 58 gemischte Aktionen, das Gate braucht 100. Das Signal ist ungemessen, nicht widerlegt | ja, die Blockade war richtig |
| Router-Wege blockiert, bis gemessen ist, wie oft Gleichstände zählen (Code: `intuition.py` Z. 298/310) | Gleichstände entscheiden in 69,5 % von 17.612 Aktionen, welche Hinweise gezeigt werden | **meine Annahme war falsch**: der Hebel ist groß |
| Gewichte nur für Warnungen behalten | Die 50 % Präzision sind der eingestellte Wert, kein Fit-Fehler; Vorschlag: Warnungen zufällig zurückhalten | offen |

Ergebnis: Retten lassen sich die Gewichte heute nicht. Der Engpass sind die Labels, nicht das Modell und nicht der Hebel.
Ohne Produktänderung sammeln sich die Labels weiter, weil jede Runde einer Session sie durch den Hook liefert.

### 3b. L1S2

| Schritt | Ergebnis |
|---|---|
| Eigene Auswertung der 7.063 Vorschläge | Ungültige Programme steigen je Reparaturrunde: 4 %, 8 %, 37 %, 47 % |
| Code-Vergleich | Im Training zeigt jede der 24.768 Reparaturzeilen genau 1 früheren Versuch; die Schleife zeigt bis zu 2 |
| Meine Hypothese | Dieser Formatbruch ist die Ursache des Scheiterns |
| Diagnose ohne Training (vorab notiert) | 2 / 1 / 0 frühere Versuche: 23 / 22 / 19 gelöst, nicht signifikant |
| Ergebnis | Der Formatbruch erzeugt die ungültigen Programme (mit 1 Versuch nur 7–8 % in Runde 2/3), aber **nicht** das Scheitern. Die Ersatzvorschläge sind gültig und trotzdem falsch |
| Korrektur | Meine Ursachenaussage war halb richtig. Der Engpass ist das Modell als Vorschlagsgeber: Es liegt weit daneben, und Rekursion gelingt nur 3 von 50 Mal |
| Entscheidung (Nutzer) | Zuerst symbolische Suche: Popper/binder-Hybrid, das Modell liefert nur Prädikate und Regelformen |

## 4. Wie haben symbolische Regression und clingo geholfen?

**clingo hat geholfen**, an drei Stellen:
- Es hat einen falschen Schritt verhindert: eine Formel oder ein Training auf dem Label „Aktion ok“. Die Regel
  `excluded(O) <= needs(O, L) & no_signal(L) & …` schloss jeden Weg aus, der dieses Label für die Hinweis-Rangfolge
  braucht. Auch die Destillation des heutigen Routers in eine Formel fiel damit weg; sie hätte das fehlende Signal nur geerbt.
- Es hat die Reihenfolge erzwungen: erst messen, ob ein Label Signal trägt, dann trainieren. Und jede Variante muss die
  feste Regel unter dem zufälligen Zurückhalten schlagen. So wurde aus dem Plan eine Liste offener Pflichten.
- Es hat die Annahmen sichtbar gemacht. Die Gleichstands-Blockade stand als eigene Regel da, deshalb wurde sie gemessen und
  verworfen, statt still mitzulaufen.

**Grenzen von clingo hier:**
- Es leitet nur ab, was in den Objekten steht. Eine falsche Annahme im Objekt führt zu einer falschen Blockade, wie bei den
  Gleichständen. Die Messung bleibt also nötig.
- Ohne Zählen und Optimieren in `vi_logic` gab es keine Bewertung „bester Plan“, nur zulässig oder unzulässig.

**Symbolische Regression im engen Sinn**, also eine aus Messdaten gefittete Formel, kam **nicht** zum Einsatz:
- Router: 58 gemischte Aktionen reichen nicht. Das Gate braucht 100, und laut Literatur ist bei so wenig Daten kein Gewinn
  gegenüber logistischer Regression zu erwarten (FEAT, CORELS; Bericht von 57).
- L1: Die symbolische Suche ist jetzt der nächste Schritt (Popper/binder). Dass binder früher 450 von 450 Aufgaben bekannter
  Form mit 5,7 Aufrufen ohne Modell löste, ist der stärkste Hinweis, dass Suche das Modell hier schlagen kann (Hypothese für
  L1S2-Aufgaben).

**Die Recherche hat geholfen**, weil sie Annahmen früh korrigierte:
- FLD (2308.07336) zeigt: Sprachliche Vielfalt spielt keine Rolle. Das widerlegte meine Rahmung zur Schwierigkeit.
- Olausson (2306.09896) zeigt: Bei gleichem Budget schlagen mehr Erstvorschläge eine tiefere Reparatur. Das passt zur
  L1-Diagnose.
- IPS (Joachims 2017) braucht Propensitäten, die die VI bereits loggt.

## 5. Bewertung und was in die VI geht

Maßstab: Passten die Ableitungen zu den späteren Messungen, und wurde ein falscher Schritt verhindert?
- 4 von 5 Plan-Ableitungen zum Router passten zur Messung, eine war falsch und wurde durch Messung korrigiert.
- Ein falscher Schritt wurde verhindert.
- Bei L1 war meine Hypothese halb richtig. Die vorab notierte Diagnose hat das sauber gezeigt.

Urteil: **gut genug als Arbeitsweise, nicht als Ersatz für Messungen.** In die VI geht deshalb ein Skill
`skill:research-plan-clingo`. Er beschreibt das Vorgehen mit genau diesen Grenzen: Funde als Objekte mit
maschinenlesbaren Hashtags, Plan als Regelsatz, Pflichten als Verstöße, jede Ableitung als Messauftrag. Den Nutzen des Skills
selbst misst die VI später über die Hinweis-Messung.

## 6. Quellen

- HyDE: arXiv 2212.10496 (ACL 2023)
- IPS / Counterfactual LTR: Joachims et al. WSDM 2017; arXiv 1805.00065; arXiv 2008.10242
- Reranker: BEIR arXiv 2104.08663; arXiv 2212.06121
- Symbolische Destillation: arXiv 2602.21307; arXiv 2507.22767; PySR arXiv 2305.01582; SRBench arXiv 2107.14351
- LLM-Urteile: UMBRELA arXiv 2406.06519; arXiv 2411.08275; arXiv 2504.12558; arXiv 2507.09483
- L1: Olausson arXiv 2306.09896; Qiu arXiv 2310.08559; Wang arXiv 2309.05660; Popper arXiv 2005.02259; DeepCoder arXiv
  1611.01989; Searchformer arXiv 2402.14083; Stream of Search arXiv 2404.03683
- Eigene Messungen: Z7e (Vorabplan f98c013), Gleichstands-Zählung (vom Koordinator nachgezählt), L1S2-Gate und
  Diagnose (Vorab-Notiz 0845cdb, Ergebnis f757a993, vom Koordinator nachgezählt)
