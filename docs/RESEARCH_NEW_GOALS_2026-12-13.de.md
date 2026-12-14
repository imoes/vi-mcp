# Öffentliche Prüfsteine machen die kleine clingo-KI messbar

Stand 13.12.2026, 10:31 UTC (`date -u`). Synthese aus vier Rechercheläufen vom selben Tag (Kleinmodell und Antwortmengenprogrammierung, Agentengedächtnis, IT-Betrieb mit Logik, Konferenzen und Benchmarks), dazu der Bericht „Ziele und Weg einer kleinen clingo-KI“ vom 06.12.2026 und die vom Koordinator geprüften Fakten.

Am meisten gewinnt das Projekt, wenn es seine intern erreichten Ziele an **öffentlichen, von anderen gemessenen Vergleichswerten** festmacht. Am besten in der Literatur verankert ist ein Faktenleser mit 0,6 bzw. 1,7 Milliarden Parametern plus clingo auf den öffentlichen Logik-Benchmarks ProntoQA, ProverQA-hard und FOLIO. Die Messlatte setzt ein feinjustiertes Qwen3-4B mit **64,4 / 43,0 / 40,39 %**. Ein Ergebnis mit höchstens 2 Milliarden Parametern fand die Recherche dort nicht ([arXiv 2601.09446](https://arxiv.org/html/2601.09446)). Für den Gedächtnisserver („VI“, virtuelle Intelligenz) zeigt die Literatur durchgängig: **Labels und Aufnahmeregeln wiegen mehr als bessere Suche.** Das Ziel 7 (Hinweise) scheitert genau am fehlenden gültigen Label. Zufällig zurückgehaltene Hinweise mit protokollierter Wahrscheinlichkeit wären eine Labelquelle, die die Recherche für Agentengedächtnis noch nirgends angewandt fand. Im IT-Betrieb lohnt nur, was vorhandene oder billig erzeugbare Labels nutzt. Das sind eingepflanzte Fehler, mit denen sich die bisher unbekannte Trefferquote (Recall) des Inventarabgleichs messen lässt, und ein Rollout-Check mit „unerreichbar“ als eigener, benannter Klasse. Für Veröffentlichungen passt von den Januar-Fristen 2027 nur der Einreichungsschluss für Vorschläge zu KONVENS 2027 am 24.01. ACL (04.01.) und IJCAI (11.01.) liegen zu nah. BabyLM 2027 und NeSy 2027 sind noch nicht ausgeschrieben. Alle Kandidaten unten sind **Vorschläge**: Keiner davon ist schon gemessen.

**Wie dieser Bericht zu lesen ist.** Hinter jeder Quelle steht, wie tief sie gelesen wurde:
- **Volltext:** ganz gelesen.
- **HTML-Auszug:** arXiv-HTML-Fassung, über ein Auszugswerkzeug gelesen. Es erfasst etwa die ersten 100.000 Zeichen, Anhänge fehlen also womöglich. Zahlen vor dem Zitieren in einem Paper am Original prüfen.
- **Tabellen:** nur die Ergebnistabellen gelesen.
- **Abstract:** nur die Zusammenfassung.
- **Suchauszug:** nur die Zusammenfassung einer Suchmaschine. Solche Angaben gelten als ungeprüft.

„Gezeigt“ heißt: in der Quelle gemessen. „Schluss“ oder **Hypothese** heißt: meine Ableitung, nicht gemessen. Alle Aufwandsangaben sind **Schätzungen**.

## Das Leitziel steht, und die Hälfte der Teilziele ist erreicht oder geschlossen

Das Leitziel hat der Nutzer am 06.12.2026 neu gefasst (vi-mcp-sr `docs/GOALS.md`): **eine kleine, effiziente KI (Qwen3-0.6B, zum Vergleich 1.7B), die in clingo-Objekten denkt.** clingo ist ein Löser für Antwortmengenprogrammierung (Answer Set Programming, im Folgenden ASP). Die KI liest Text als Fakten, schreibt und prüft clingo-Programme, findet Regeln durch symbolische Suche und wählt Kontext mit einem kleinen, auf Symbolen trainierten Router. Sie urteilt nach ausdrücklich genannten philosophischen Prinzipien und formuliert ihre Schlüsse auf Deutsch und Englisch, erzeugt aus der Logik. Jede Aussage ist mit clingo prüfbar. Die Ergebnisse sollen ein besserer Gedächtnisserver (VI) und ein Paper für BabyLM sein, einen Workshop und Wettbewerb für kleine Sprachmodelle.

Stand am 13.12.2026, wie vom Koordinator geliefert („Z“ steht für Ziel):

| Ziel | Inhalt | Stand 13.12.2026 |
|---|---|---|
| Z1 | Lesen: Text → Fakten | **Erreicht, am 12.12. geschlossen.** clingo plus Rückfall auf Textspannen: 670/800 = **83,75 %** auf einem frischen Satz. Die Prüfbewertung (Audit) steht aus. |
| Z2 | Regeln finden durch symbolische Suche | Stufe 1 (Fenstertest) gültig: Das Beschneiden des Suchraums ist korrekt und schadet nicht. Ein Wiederholungslauf zweier Vergleichsarme nach einer Korrektur am Löser läuft. Langfristziel 35/40. **Eine gelernte Regelbibliothek hat die Suche verschlechtert:** ohne Bibliothek 18, mit Bibliothek 15. |
| Z3 | Programme schreiben und prüfen | Teilziel Z3-F erfüllt (Kennzahl testCFN 1,0). |
| Z4 | Urteilen nach Prinzipien (Philosophie) | Ein **untrainiertes Qwen3-4B liest einen Satz pro Aufruf: 468/478 Einträge exakt.** 1.7B scheitert an Sätzen mit 2–3 Fakten. Stufe 4 (mechanisches Zerlegen in Teilsätze) läuft. Trainierte 0.6B-Leser hängen vom Zufallsstartwert ab. |
| Z5 | — | Geschlossen, kein Gewinn. |
| Z6 | Zwei-Schritt-Suche im Gedächtnis | **Erfüllt und eingeschaltet:** Kennzahl „both@4“ (beide Belege unter den ersten vier Treffern) **81,1 % gegen 6,4 %**. |
| Z7 | Hinweise (Router wählt Kontext) | **Noch kein gültiges Label.** Maschinell erzeugte Hinweise werden zu 0,3 % als genutzt gemeldet, Hinweise anderer Agenten zu 21,7 %. Der Effekt beim Zurückhalten liegt bei etwa null (+0,8 Prozentpunkte, Konfidenzintervall −4,2 bis +7,2). Die nächste Auswertungsstufe (intern „Stufe S“) ist heute fällig. |
| Z8 | Eigenes RAG (Retrieval-Augmented Generation, Antworten mit nachgeschlagenem Kontext) | 65,75 % gegen 70,75 %, pausiert. |
| Z9 | — | Erfüllt. |
| Z10 | BabyLM-Paper | Das Paper zur Arbeitsteilung (Modell liest, Löser leitet ab) ist **heute bereinigt veröffentlicht**. |
| Z11 | — | Geschlossen. |
| Z12 | Denken in clingo | **Am 07.12. erfüllt: 0,94 auf ungesehenen Formulierungen.** Ein Folgeversuch mit Experten-Iteration (das Modell lernt aus seinen eigenen, geprüften Lösungen) wird ausgewertet. |
| Z13 | Fragen an die VI über clingo | **Schwelle bestanden: 4 falsche von 599.** Das Einschalten hat der Nutzer zurückgestellt. |
| Z14/Z15 | Rollout-Prüfung und Inventarabgleich | Am 02.12. geschlossen. Die Rollout-Prüfung markierte 12 von 51, davon waren **84,9 % Fehlalarme**. Inventar: **Präzision 82/88**. |
| Z16 | Ursachen von Störungen | Nicht prüfbar: **0 dokumentierte Ursachen**. |
| Z17 | Prosa aus Logik | Läuft heute: Abstimmung, Schwelle, Dreiarm-Vergleich. |

Das Muster in dieser Tabelle prägt alles Folgende. Wo das Projekt eigene, saubere Labels erzeugen konnte, hat es Ziele erreicht: Lesen, Denken in clingo, Zwei-Schritt-Suche und VI-Fragen. Wo die Labels fehlen oder verrauscht sind, steht es still: Hinweise, Störungsursachen, Rollout-Prüfung. Die neuen Kandidaten setzen deshalb an zwei Stellen an. Erstens hängen sie gezeigte Stärken an **öffentliche Messlatten**. Zweitens **erzeugen** sie die fehlenden Labels, statt besser zu raten.

## Kleinmodell plus Löser: Die Literatur hat eine Lücke unter 2 Milliarden Parametern

Seit Mitte 2025 hat sich das Feld von „das Sprachmodell schreibt ASP in einem Zug“ zu **Rückkopplungsschleifen mit dem Löser** und zur **deterministischen Prüfung von Übersetzungen** bewegt. Fast alle starken Ergebnisse stammen von Modellen mit 7–8 Milliarden Parametern oder von den größten kommerziellen Modellen. Die Recherche fand keine Arbeit aus 2025–2026, die ein Modell mit höchstens 2 Milliarden Parametern ASP-Fakten oder -Programme auf einem öffentlichen Benchmark mit ungesehenen Formulierungen schreiben lässt. Genau dort liegen die Stärken des Projekts.

### Kandidat 1: Ein Faktenleser unter 2 Milliarden Parametern schlägt das feinjustierte 4B-Modell auf öffentlichen Logik-Benchmarks

**Anderswo gemessen.** Thatikonda et al. haben Gemma-3-4B, Phi-4-mini, Qwen2.5-3B und Qwen3-4B-Instruct trainiert. Das Verfahren war überwachtes Feinjustieren (SFT) mit LoRA (Low-Rank Adaptation, ein sparsames Feinjustierverfahren) auf etwa 10.400 Übersetzungen in Prädikatenlogik erster Stufe (FOL), die der Beweiser Prover9 gefiltert hatte. Innerhalb der Trainingsverteilung erreichen sie auf ProofWriter **92,8–97,8 %**. Außerhalb der Trainingsverteilung bleibt Qwen3-4B schwach: ProntoQA **51,6 %**, mit schrittweiser Erzeugung **64,4 %**; ProverQA-hard **40,8 %** bzw. **43,0 %**; FOLIO **40,39 %** ([arXiv 2601.09446](https://arxiv.org/html/2601.09446), Tabelle 2; HTML-Auszug). Zum Vergleich: LLASP, ein Gemma-2B-Modell, das auf etwa 3,7 Millionen Vorlagenpaare für ASP feinjustiert wurde, erreichte auf seinen Vorlagen 0,89 syntaktische und semantische Richtigkeit. **Zehn Umformulierungen je Aufgabe „generalisierten nicht erfolgreich“** ([arXiv 2407.18723](https://ar5iv.labs.arxiv.org/html/2407.18723), Abschnitt 5.4; HTML-Auszug). FOL-Proof zeigt außerdem, wie man Übersetzer fair bewertet: Ausbeute (Anteil beantworteter Fragen) und Genauigkeit auf den beantworteten Fragen getrennt ausweisen. Auf ProofWriter beantworten rohe Übersetzer der 7B-Klasse 40,7 % der Fragen mit 87,2 % Genauigkeit. Zertifiziert mit Rückfall sind es **79,0 % mit 88,0 %** ([arXiv 2611.33078](https://arxiv.org/html/2611.33078), Tabelle 3; HTML-Auszug, Titel vom Koordinator bestätigt).

**Warum das Projekt dafür steht.** Ziel 12 hat 0,94 auf ungesehenen Formulierungen gezeigt, also genau auf der Achse, an der LLASP scheiterte. Ziel 1 nutzt bereits das Muster „zertifiziert mit Rückfall“ (clingo plus Textspannen, 83,75 %). Ziel 4 liefert die mechanische Zerlegung in Teilsätze und den Befund, dass ein untrainiertes 4B-Modell Satz für Satz 468/478 exakt liest. **Schluss:** Ein Leser, der nur Fakten ausgibt, während die Regeln fest im clingo-Programm stehen, umgeht ein Problem, an dem die 8B-Modelle in arXiv 2512.17093 scheiterten: Sie konnten keine eigenen ASP-Trainingsdaten erzeugen ([arXiv 2512.17093](https://arxiv.org/html/2512.17093); HTML-Auszug).

**Test auf ungesehenen Daten.**
- **Leser:** Qwen3-1.7B und 0.6B als Leser pro Teilsatz, trainiert nur auf künstlichen oder ProofWriter-artigen Daten, nie auf den Testsätzen.
- **Testsätze:** ProntoQA und ProverQA-hard mit je 500 Fragen, nach derselben Teilmengendefinition wie arXiv 2601.09446. Diese Definition muss vor der Vorregistrierung aus Paper oder Code gelesen werden.
- **Berichtet werden:** Ausbeute und Genauigkeit auf den beantworteten Fragen getrennt, zertifiziert und mit Rückfall.
- **Zweitziel FOLIO:** Die dreiwertige Klasse „Unbekannt“ wird über vorsichtige und mutige Folgerung in ASP abgebildet (cautious vs. brave consequence). **Hypothese:** Das ist eine Kodierungsidee. ASP nimmt eine geschlossene Welt an, FOLIO eine offene, deshalb sind klassische Negation und Wahlregeln nötig. Diese Kodierung ist ungetestet.

**Falsifikator.** Liegt beim 1.7B-Weg die untere Grenze des 95-%-Konfidenzintervalls nicht über **64,4 % (ProntoQA) und 43,0 % (ProverQA-hard)**, ist der Kandidat widerlegt. Er ist auch widerlegt, wenn der 0.6B-Weg auf ProofWriter unter dem 4B-Modell mit fünf Beispielen im Prompt liegt. Für alle vier Modelle liegt dieser Wert zwischen 58,3 und 68,7 %.

**Aufwand (Schätzung).** 4–6 Arbeitstage für die Datenkonverter, die Fakten-Kodierung und die Vorregistrierung. Unter 12 Stunden auf einer kleinen Grafikkarte. Weil die Daten öffentlich sind, fällt das unter die bestehende Rahmenfreigabe vom 10.12.

### Kandidat 2: Gitter- und Zebra-Rätsel mit fester Regelbasis, wo 8B-Modelle bei 21 % stehen

**Anderswo gemessen.** Schrader et al. kombinieren SFT auf vom Löser geprüften Teilkodierungen mit einer vom Löser geführten Suche zur Testzeit (beste von 5 Lösungen). Damit erreicht Qwen3-8B auf LogicPuzzles **0,0 → 24,3 → 43,2 %** und auf GridPuzzles **0,0 → 12,4 → 21,2 %**. GridPuzzles hat keinen Trainingsteil ([arXiv 2512.17093](https://arxiv.org/html/2512.17093), Tabelle 1; HTML-Auszug). Die Größe des Testsatzes ist im Text widersprüchlich angegeben (74 Rätsel, davon 26 auch im Training; im Anhang „alle 100“). Das muss vor einer Nutzung als Messlatte geklärt sein. ZebraLogic zeigt einen „Fluch der Komplexität“: Die Genauigkeit fällt mit der Rätselgröße auch bei großen Modellen ([arXiv 2502.01100](https://arxiv.org/abs/2502.01100); Abstract). Laut Blog von 2024 lösen 7–10B-Modelle **unter 1 %** der schweren Rätsel ([HF-Blog](https://huggingface.co/blog/yuchenlin/zebra-logic)). Der technische Bericht zu Qwen3 nennt für ZebraLogic im Denkmodus **30,3 / 63,2 / 81,0** für 0,6B / 1,7B / 4B ([arXiv 2505.09388](https://arxiv.org/abs/2505.09388); frühere Recherche vom 06.12., etwa 75 % des Volltexts). Die größten Modelle erreichen mit ASP und Überarbeitungsschleife 88,5 % (ZebraLogic XL) bzw. 71,3 % (XXL) ([arXiv 2604.27960v2](https://arxiv.org/html/2604.27960v2), Tabelle 3; HTML-Auszug). Die ZebraLogic-Lösungen sind nur auf Antrag zugänglich ([HF-Blog](https://huggingface.co/blog/yuchenlin/zebra-logic)).

**Warum das Projekt dafür steht.** Die Regeln eines Gitterrätsels sind fest: ein Wert je Zelle, alle verschieden. Nur die Hinweise ändern sich. Das ist genau der Aufbau „Leser pro Satz plus festes Programm“ aus den Zielen 1 und 4. **Schluss:** Löst clingo die Kodierung exakt, ist die Fehlerquote gleich der Lesefehlerquote. Dann sollte die Genauigkeit kaum von der Gittergröße abhängen.

**Test auf ungesehenen Daten.**
- **Leser:** Qwen3-0.6B und 1.7B geben nur Hinweis-Fakten aus.
- **Testsätze:** GridPuzzles vollständig (ungesehen, weil kein Trainingsteil existiert), der LogicPuzzles-Testteil und eine nach Größe geschichtete ZebraLogic-Stichprobe.
- **Kontrolle im selben Modell (mein Vorschlag):** Pro Größenklasse muss der Weg den Denkmodus desselben Qwen3-Modells schlagen.

**Falsifikator.** Der Leser mit höchstens 1,7 Milliarden Parametern plus clingo kommt auf GridPuzzles nicht über **21,2 %**. Oder die Genauigkeit fällt mit der Gittergröße so steil wie bei den 8B-Modellen. Dann käme die Robustheit nicht aus der Arbeitsteilung.

**Aufwand (Schätzung).** 5–8 Arbeitstage, vor allem für die Abdeckung der Hinweistypen. Dazu Wartezeit für den Datenzugang zu ZebraLogic. Wenig Rechenzeit.

### Kandidat 3: Was der Löser zurückmelden soll, zählt mehr als die Zahl der Runden

**Anderswo gemessen.** FOL-Proof hat Reparaturschleifen mit Modellen der 7B-Klasse (Qwen2.5-7B, Mistral-7B, Phi-3.5-mini) auf 500 Kandidaten verglichen, mit bis zu 3 Versuchen. Ein blindes „Versuch es nochmal“ repariert **4,8 %**, eine reine Diagnose 22,8 %. Werden die zulässigen Lesarten offengelegt, sind es **62,6 %** ([arXiv 2611.33078](https://arxiv.org/html/2611.33078), Tabelle 4; HTML-Auszug). Olausson et al. fanden: Bei gleichem Budget schlagen **mehr Erstversuche mehr Reparaturrunden**. Die Selbstreparatur von CodeLlama-13B lag auf APPS bei 1,1 % ([arXiv 2306.09896](https://arxiv.org/abs/2306.09896); frühere Recherche). Bei LLM+ASP mit den größten Modellen treibt die Selbstkorrektur den Gewinn: 54,6 → 78,0 % im Mittel. Das schwächste Modell brauchte 5,43 Überarbeitungen. Eine kompakte Referenz von etwa 2.600 Token schlug eine ausführliche von etwa 22.000 (73,1 gegen 70,0 %). Als Grenze nennen die Autoren, dass der Löser bei unerfüllbaren Programmen (UNSAT) kaum etwas zurückmeldet ([arXiv 2604.27960v2](https://arxiv.org/html/2604.27960v2), Tabellen 2 und 3; HTML-Auszug).

**Warum das Projekt dafür steht.** Ziel 12 ist erreicht, und der Folgeversuch mit Experten-Iteration wird gerade ausgewertet. clingo kann widersprüchliche Kerne (unsat cores) liefern, unbenutzte Fakten zeigen und Antwortmengen zählen. Damit lässt sich ohne Goldlabel eine strukturierte Diagnose bauen, zum Beispiel: „Anzahl der Antwortmengen ist nicht 1“. **Schluss:** Zusammen sprechen FOL-Proof und Olausson für eine Entwurfsregel. Für kleine Modelle zählt der *Inhalt* der Rückmeldung mehr als die Zahl der Runden.

**Test auf ungesehenen Daten.** Vier Arme bei **gleichem Token-Budget** auf einem zurückgehaltenen Rätsel- oder Lesesatz, jeweils mit 0,6B, 1,7B und 4B:
- Arm 1: unabhängiges Neuziehen (beste von N)
- Arm 2: blindes „nochmal“
- Arm 3: rohe clingo-Fehler- oder UNSAT-Meldung
- Arm 4: strukturierte Diagnose (welcher Hinweis widerspricht, welche Fakten fehlen oder bleiben ungenutzt)

**Hypothese aus den Quellen:** Arm 4 schlägt Arm 1, und Arm 1 schlägt die Arme 2 und 3.

**Falsifikator.** Arm 4 schlägt Arm 1 bei gleichen Token nicht um den vorab festgelegten Abstand. Dann lohnt Reparatur in dieser Größe nicht, wie bei Olausson.

**Aufwand (Schätzung).** 3–5 Arbeitstage. Mehrere Läufe von je unter 12 Stunden auf einer kleinen Grafikkarte.

### Kandidat 4: Standardregeln mit Ausnahmen, verbunden mit den Philosophie-Regelwerken

**Anderswo gemessen.** Auf MultiLogicNMR, einem Benchmark für nichtmonotones Schließen, erreichen die größten Modelle mit ASP **92,9 % (skeptisch) und 84,3 % (gutgläubig)**. Mit SMT, einem anderen Lösertyp (Satisfiability Modulo Theories), sind es nur 35,8 bzw. 35,0 %. Auf BoardgameQA, mit anfechtbaren Regeln und Vorrangbeziehungen, brachte LLM+ASP **keinen Gewinn** ([arXiv 2604.27960v2](https://arxiv.org/html/2604.27960v2), Tabelle 6; HTML-Auszug). Aus der früheren Recherche: Deontische Logik (die Logik von Geboten und Verboten) erklärt 68–77 % der Bioethik-Fälle, Prädikatenlogik nur 13–15 % ([arXiv 2601.05705](https://arxiv.org/abs/2601.05705); Volltext laut Bericht vom 06.12.).

**Warum das Projekt dafür steht.** Die Philosophie-Prinzipien aus Ziel 4 sind Regelwerke mit Standardregeln und Ausnahmen, und sie haben Testwelten. Diese Testwelten können Trainingsdaten erzeugen, ohne Testdaten zu sehen. Das untrainierte 4B-Modell liest Satz für Satz fast fehlerfrei. Das 1.7B-Modell scheitert an Sätzen mit mehreren Fakten, und genau daran arbeitet Stufe 4.

**Test auf ungesehenen Daten.** Ein Leser mit höchstens 4 Milliarden Parametern übersetzt Regeln mit Ausnahmen in ASP mit Negation durch Fehlschlagen (default negation). Getestet wird auf MultiLogicNMR (skeptisch und gutgläubig) und auf BoardgameQA. Trainiert wird nur auf Daten aus den Testwelten der Philosophie-Pakete.

**Falsifikator.** Der Leser bleibt unter dem Wert von DeepSeek-V3 plus ASP. Dieser Einzelwert je Benchmark ist noch nicht aus Tabelle 1 von arXiv 2604.27960 entnommen und muss vor der Vorregistrierung gelesen werden. Oder er bringt auf BoardgameQA keinen Gewinn gegenüber demselben Modell ohne Löser.

**Aufwand (Schätzung).** 5–8 Arbeitstage. Sinnvoll erst nach dem Ergebnis von Stufe 4 in Ziel 4.

### Kandidat 5: Den Schaden der Regelbibliothek in Ziel 2 als Mechanismus prüfen

**Anderswo gemessen.** Forgetgol zeigt für induktive Logikprogrammierung (ILP, Regeln aus Beispielen lernen): Wer gelernte Programme als Hintergrundwissen behält, **vergrößert den Hypothesenraum**. Vergessen senkt Raumgröße und Stichprobenbedarf. Forgetgol schlägt „alles behalten“ und „alles vergessen“ auf über 10.000 Aufgaben ([arXiv 1911.06643](https://arxiv.org/abs/1911.06643); Abstract). Cropper et al. entfernen per ASP-Vorverarbeitung Regeln, die nie Teil einer optimalen Hypothese sein können. Die Lernzeit fällt nach 10 Sekunden Vorverarbeitung **„von über 10 Stunden auf nur 2 Sekunden“**, bei gleicher Genauigkeit ([arXiv 2506.06739](https://arxiv.org/abs/2506.06739v2); Abstract). Zu Bibliotheken, die Sprachmodelle lernen: Wiederverwendung ist „extrem selten“. Die Gewinne kommen aus Selbstkorrektur und Selbstkonsistenz ([arXiv 2410.20274](https://arxiv.org/abs/2410.20274); Abstract), und sie „verschwinden, sobald der Rechenaufwand berücksichtigt wird“ ([arXiv 2504.03048](https://arxiv.org/abs/2504.03048); Abstract).

**Warum das Projekt dafür steht.** Ziel 2 hat den Befund schon: ohne Bibliothek 18, mit gelernter Bibliothek 15. Außerdem ist der Fenstertest der Stufe 1 gültig, das Beschneiden des Suchraums ist also korrekt. **Hypothese** (passt zu den Quellen, ist aber nicht gemessen):
- (a) Jeder Bibliothekseintrag fügt an jeder Position im Regelrumpf eine Verzweigung hinzu.
- (b) Einträge helfen nur, wenn sie die Zielprogramme kürzer machen, also nur bei gemessener Wiederverwendung.
- (c) Viele Einträge sind im Sinne Croppers redundant oder „sinnlos“.

**Test auf ungesehenen Daten.** Auf zurückgehaltenen Induktionsaufgaben, mit vor dem Test eingefrorener Bibliothek, werden drei Größen gemessen:
- der Verzweigungsgrad mit und ohne Bibliothek
- die Wiederverwendungsrate der Einträge in gefundenen Lösungen
- der Anteil der Einträge, den eine Vorverarbeitung nach Cropper entfernt

Dazu kommt ein Arm „beschnittene Bibliothek“. Verglichen wird bei gleichem Rechenaufwand mit der reinen Aufzählung.

**Falsifikator.** Die beschnittene Bibliothek ist bei gleicher Zahl gelöster Aufgaben immer noch langsamer als gar keine. Oder Einträge mit hoher Wiederverwendung bremsen trotzdem.

**Aufwand (Schätzung).** 2–4 Arbeitstage, nur Prozessorzeit. Die vorhandenen Läufe aus Ziel 2 werden wiederverwendet.

### Kandidat 6: Deutsche Prosa aus Antwortmengen, gemessen an der Parallel Meaning Bank

**Anderswo gemessen.** Die Parallel Meaning Bank (PMB) 4.0.0 enthält deutsche Bedeutungsdarstellungen (DRS, Discourse Representation Structures). Der Goldteil hat 1.730 Trainings-, 552 Entwicklungs- und 545 Testdokumente. Das beste mBART-Modell erzeugt daraus deutschen Text mit **BLEU 56,3 / METEOR 40,8 / COMET 76,7**. Das sind automatische Textvergleichsmaße; für Englisch liegen sie bei 74,5 / 54,8 / 102,4. In der menschlichen Bewertung bewahren nur **54,0 % der deutschen Ausgaben die Bedeutung**, Grammatik ist zu 85,0 % in Ordnung, und 26,4 % sind perfekt. Für Englisch sind es 87,0 % Bedeutung ([arXiv 2306.00124](https://arxiv.org/pdf/2306.00124), Tabellen 1, 4 und 8; Volltext). WebNLG gibt es auf Deutsch nur als maschinell übersetzte Daten (Suchauszug). Die Recherche fand für 2024–2026 keine deutsche Aufgabe „Logik → Text“ und keinen Wettbewerb „ASP → Text“.

**Warum das Projekt dafür steht.** Ziel 17 läuft heute. Eine Grammatik in clingo bewahrt die Bedeutung schon durch ihre Bauart. Interessant sind daher **Abdeckung** und **Grammatikalität**, nicht die Semantik. **Wichtiger Schluss für Ziel 17 und die Philosophie-Prosa:** In FOL-Proof erreicht eine formale Rundreise-Prüfung (Text zurück in Logik übersetzen und vergleichen) nur 58,3–86,0 % balancierte Genauigkeit ([arXiv 2611.33078](https://arxiv.org/html/2611.33078), Tabelle 2; HTML-Auszug). Eine bestandene Rundreise ist also **kein Beweis** für Richtigkeit. Der Gleichheitstest der Antwortmengen auf Testwelten kommt der deterministischen Prüfung von FOL-Proof näher und sollte das Hauptkriterium sein.

**Test auf ungesehenen Daten.**
- **Daten:** die deutschen Gold-DRS des PMB-Testteils, umgewandelt in ASP-Fakten.
- **Gemessen wird:** die Abdeckung (Anteil der Bedeutungen, die die Grammatik ausdrücken kann), BLEU, METEOR und COMET gegen die mBART-Werte und eine menschliche Prüfung von Grammatik und Bedeutung.
- **Machbarkeit offen:** Ob die Umwandlung von DRS in ASP verlustfrei ist, ist ungeprüft (Hypothese). Das muss eine Vorprüfung klären.

**Falsifikator.** Die Abdeckung liegt unter einem vorab festgelegten Anteil, oder die menschlich bewertete Bedeutungstreue auf den abgedeckten Fällen liegt nicht über 54 %.

**Aufwand (Schätzung).** 6–10 Arbeitstage, davon die Umwandlung DRS → ASP als größte Unbekannte. Keine Grafikkarte nötig. Dazu einige Stunden menschliche Bewertung.

## Gedächtnisserver: Labels und Aufnahmeregeln wiegen mehr als bessere Suche

Die Literatur zu Agentengedächtnis 2024–2026 hat drei Botschaften für die VI. Erstens sind die Spitzenwerte von Gedächtnisprodukten selbst berichtet und hängen vom Bewertungsmodell ab. Auf dem strengsten unabhängigen Benchmark, MemoryAgentBench, liegen **Mem0 bei 21,1, Zep bei 24,0, BM25 bei 41,5** und Langkontextmodelle bei 46,9–49,6. BM25 ist ein einfaches Stichwortverfahren ([arXiv 2507.05257v3](https://arxiv.org/html/2507.05257v3), Tabelle 3; HTML-Auszug). Auf identischen Ausgaben weichen ein strenges Maß (Token-F1) und ein großzügiges Bewertungsmodell um **27,5 Punkte** voneinander ab ([arXiv 2606.22030](https://arxiv.org/abs/2606.22030); Volltext). Zweitens heißt Finden nicht Nutzen. In MERIT handeln Agenten bei 45 % der Fälle nicht nach einem korrekt gefundenen Wert: 55 schwere Episoden, nur in 30 genutzt ([arXiv 2609.05441](https://arxiv.org/html/2609.05441v1); HTML-Auszug, Titel vom Koordinator bestätigt). Drittens hat sich die Forschung zu geteiltem Gedächtnis 2026 von „mehr teilen“ zu **Aufnahme und Herkunft** verschoben.

### Kandidat 7: Zufälliges Zurückhalten als Labelquelle für den Hinweis-Router

**Anderswo gemessen.** AgentMemRec wählt Gedächtnisinhalte mit einem kleinen Ranking-Modell aus (LightGBM, 10 billige Merkmale, trainiert auf 152 Fragen), ganz ohne Sprachmodell-Aufrufe. Es erreicht **80,7 / 89,4** gegen 79,8 / 89,1 für eine Neusortierung durch ein Sprachmodell mit 64 Aufrufen und ist dabei 3,2-mal billiger. Es lernt aber **nicht aus dem laufenden Gebrauch**. Es nutzt **keine kontrafaktische Bewertung** wie die Gewichtung mit der inversen Zeigewahrscheinlichkeit (IPS, inverse propensity scoring) und korrigiert keine Verzerrung durch Position oder Sichtbarkeit. „Lernen aus Gebrauch“ nennen die Autoren als nächsten Schritt ([arXiv 2610.34673](https://arxiv.org/html/2610.34673); HTML-Auszug, Titel vom Koordinator bestätigt). ProactRL vergleicht gepaarte Fortsetzungen aus demselben Ausgangszustand, einmal mit und einmal ohne Nachschlagen, und meldet bis zu 32 % relativen Erfolgsgewinn ([arXiv 2604.20572](https://arxiv.org/abs/2604.20572); Abstract). Kontrafaktische Bewertung über Ranglisten ist bei Empfehlungssystemen Standard ([arXiv 2406.10030](https://arxiv.org/html/2406.10030); Suchauszug). Die Recherche fand **kein Paper, das sie auf Agentengedächtnis oder Hinweisauswahl anwendet.** Grobe Labels von Bewertungsmodellen machten in einer Studie die Pflege des Gedächtnisses inkonsistent ([arXiv 2505.16067](https://arxiv.org/html/2505.16067v2); HTML-Auszug).

**Warum das Projekt dafür steht.** Ziel 7 hat kein gültiges Label, und die Selbstauskunft „genutzt“ ist stark verzerrt: 0,3 % gegen 21,7 %. Einen Rückhalte-Mechanismus gibt es schon, denn der Effekt von +0,8 Prozentpunkten wurde damit gemessen. **Schluss:** Der Unterschied 0,3 % gegen 21,7 % passt zu MERITs „Skepsis gegenüber der Herkunft“. Agenten handeln nach dem, was sie als eigen oder belegt erkennen. Selbstauskunft ist daher das falsche Label, das gepaarte Ergebnis mit und ohne Hinweis das richtige.

**Test auf ungesehenen Daten.**
- **Protokoll:** Jeder Hinweis wird mit bekannter, protokollierter Wahrscheinlichkeit zurückgehalten.
- **Bewertung:** Auf einem frischen Zeitfenster schätzen IPS und doppelt robuste Schätzer den Wert eines neuen Routers. Diese Schätzung wird mit einem kleinen direkten A/B-Vergleich abgeglichen.
- **Nutzungsmaß:** verhaltensbasiert statt Selbstauskunft, also ob die nächste Aktion den Wert oder Befehl aus dem Hinweis enthält.

**Falsifikator.** Die kontrafaktische Schätzung und der A/B-Vergleich widersprechen sich außerhalb ihrer Konfidenzintervalle. Oder die effektive Stichprobengröße reicht nach dem vorab festgelegten Fenster nicht, um null auszuschließen. Dann sind die Labels bei diesem Verkehr nicht bestimmbar, und auch das wäre ein Ergebnis.

**Aufwand (Schätzung).** 3–5 Arbeitstage Code. Die Laufzeit ist Kalenderzeit, bestimmt vom Verkehr. Den nötigen Verkehr hat die Recherche nicht geschätzt, das ist eine offene Vorbedingung.

### Kandidat 8: Eine Hinweisauswahl, die auch „kein Hinweis“ sagen kann

**Anderswo gemessen.** In AgentMemRec kosten plausible, aber falsche Füllinhalte („Beinahe-Treffer“) **17,7 Punkte** bei Qwen3-32B und 4,7 bei DeepSeek. Zufällige Füllinhalte kosten 7,0 bzw. nichts Messbares. Die Vollständigkeit der Auswahl korreliert mit der Genauigkeit (**Spearman 0,95 über 11 Varianten**) ([arXiv 2610.34673](https://arxiv.org/html/2610.34673); HTML-Auszug). Bei vorausschauenden Aufgaben fallen RAG und A-Mem unter die Grundlinie ohne Gedächtnis ([arXiv 2611.05731](https://arxiv.org/pdf/2611.05731); nur Suchauszug).

**Warum das Projekt dafür steht.** Der Erfolg von Ziel 6 (81,1 % gegen 6,4 %) ist **Schluss:** dasselbe Phänomen wie AgentMemRecs Vollständigkeit der Auswahl. Ziel 7 zeigt dagegen immer vier Hinweise. **Hypothese:** Feste vier Hinweise mit Beinahe-Treffern heben den Nutzen der guten auf. Das passt zu +0,8 Prozentpunkten mit einem Konfidenzintervall über null.

**Test auf ungesehenen Daten.** Auf einem künftigen Zeitfenster, das nicht zum Abstimmen benutzt wurde, tritt eine Auswahl von 0–4 Hinweisen mit kalibrierter Option „kein Hinweis“ gegen die heutigen vier an. Gemessen wird der Aufgabenerfolg mit einem strengen, ergebnisbasierten Maß.

**Falsifikator.** Das Konfidenzintervall der Differenz schließt null ein oder liegt darunter. Oder die Enthaltungsrate liegt über 80 % ohne Erfolgsgewinn; dann versteckt die Auswahl nur.

**Aufwand (Schätzung).** 3–5 Arbeitstage. Braucht die Labels aus Kandidat 7, sollte also danach kommen.

### Kandidat 9: Unabhängige Quellen zählen, bevor Wissen aus dem Netz aufgenommen wird

**Anderswo gemessen.** Ein Benchmark zur Aufnahme in geteiltes Gedächtnis hat 8 Aufnahmeregeln mit 4 Agentenfamilien getestet. Eine Sperre nach erklärtem Quelltyp senkt die Übernahme falscher Aussagen auf **0,06–0,09**, gegen 0,22–0,47 bei anderen Regeln. Steht eine falsche Aussage unwidersprochen im Gedächtnis, wiederholt der Nutzer sie in **97–99 %** der Proben. Keine Regel ohne Orakel weist falsche Aussagen über alle Varianten hinweg ab ([arXiv 2609.30813](https://arxiv.org/abs/2609.30813); Abstract, Titel vom Koordinator bestätigt). In der Simulation von Nous ist Vertrauen, das aus dem Inhalt abgeleitet wird, manipulierbar: Ein selbstbewusst formuliertes Gift erhält Verlässlichkeit 0,96. Ein durch die Herkunft gedeckeltes Vertrauen hält den Angriffserfolg bei **0 % gegen 100 %**. Die dafür nötige Herkunftsverfolgung ist beschrieben, aber nicht implementiert ([arXiv 2606.22030](https://arxiv.org/abs/2606.22030); Volltext). CAMA beschreibt falsche Mehrheiten aus Kopien derselben Quelle, nennt im Abstract aber keine Zahlen ([arXiv 2608.19701](https://arxiv.org/abs/2608.19701); Abstract).

**Warum das Projekt dafür steht.** Die VI tauscht Wissen mit anderen Servern aus und führt Kanten und Herkunft je Objekt. **Schluss:** Wie viele Quellen über Ketten aus Kopien und Umformulierungen tatsächlich unabhängig sind, lässt sich als Graphanfrage in clingo zählen statt mit einem neuronalen Schätzer.

**Test auf ungesehenen Daten.** Ein zurückgehaltener Satz wahrer und falscher Aussagen wird eingespielt, verbreitet über Kopien, Umformulierungen und „autoritative“ Umformulierungen. Danach gilt die Aufnahme- oder Beförderungsregel nur oberhalb einer Schwelle unabhängiger Quellen.

**Falsifikator.** Die Übernahme falscher Aussagen liegt über 0,10, oder weniger als 0,80 der wahren Aussagen bleiben erhalten. Laut arXiv 2609.30813 schaffte keine Regel ohne Orakel beides.

**Aufwand (Schätzung).** 4–6 Arbeitstage, nur Prozessorzeit.

### Kandidat 10: Der Löser entscheidet, welcher Wert aktuell gilt

**Anderswo gemessen.** Beim Zusammenführen von Fakten über mehrere Schritte (FactConsolidation multi-hop) schafft in MemoryAgentBench **kein Verfahren mehr als 7,0 %**, die meisten liegen bei 2–5 %. o4-mini fällt von 80,0 % bei 6.000 Token auf 14,0 % bei 32.000 ([arXiv 2507.05257v3](https://arxiv.org/html/2507.05257v3); HTML-Auszug). In MERIT schlagen Speicher, die beim Schreiben aktualisieren, die reine Suche bei geänderten Fakten um **+0,44 [+0,36; +0,53]** (gpt-4.1-mini), +0,38 (GPT-4.1) und +0,28 (Haiku 4.5). Bessere Suche brachte nur +0,10 bis +0,25. Andere Umsetzungen des Schreibwegs verschoben die Ergebnisse um bis zu 60 Punkte ([arXiv 2609.05441](https://arxiv.org/html/2609.05441v1); HTML-Auszug).

**Warum das Projekt dafür steht.** Die VI-Schnittstelle kennt bereits das Ersetzen von Objekten (Parameter `supersedes` von `vi_learn`) und das Widerlegen (`vi_refute`), sichtbar in den Werkzeugbeschreibungen dieser Sitzung. Ziel 13 hat gezeigt, dass Fragen an die VI über clingo fast fehlerfrei laufen (4 falsch von 599).

**Test auf ungesehenen Daten.** Zurückgehaltene Änderungsproben nach dem Muster von FactConsolidation, dazu echte ersetzte und widerlegte Objekte. clingo liefert den aktuellen Wert und die ersetzten Werte. Die Zielmarke setzt ein Vorversuch auf getrennten Daten fest. Die Rechercheunterlage schlägt mindestens 50 % vor.

**Falsifikator.** Keine Verbesserung gegenüber dem Zwei-Schritt-Suchweg auf den zurückgehaltenen Proben. Oder mehr als die Hälfte der Fehler geht auf fehlende Ersetzungskanten zurück. Dann ist der Schreibweg der Engpass und nicht der Löser, wie MERIT warnt.

**Aufwand (Schätzung).** 3–5 Arbeitstage, nur Prozessorzeit.

### Kandidat 11: Vom Löser belegte Antworten mit Enthaltung als Grundlage, um Ziel 13 einzuschalten

**Anderswo gemessen.** Die Recherche fand **keine Arbeit, die Antworten aus Agentengedächtnis mit einem Löserbeweis ausgibt und deren Präzision und Enthaltung misst**. VerMem nutzt Prüfer nur im Training ([arXiv 2608.03137](https://arxiv.org/abs/2608.03137); Abstract). LongMemEval bewertet Enthaltung als eigene Fähigkeit ([arXiv 2410.10813](https://arxiv.org/abs/2410.10813); Abstract).

**Warum das Projekt dafür steht.** Ziel 13 hat die Schwelle bestanden, aber das Einschalten ist zurückgestellt. Eine Messung der korrekten Enthaltung gibt dem Nutzer eine belegte Grundlage für diese Entscheidung. Die Fehlerquote auf beantworteten Fragen ist schon bekannt. Offen ist, wie die VI Fragen behandelt, deren Antwort sie nicht hat.

**Test auf ungesehenen Daten.** Ungesehene Fragen mit Goldantwort, darunter ein vorab festgelegter Anteil, dessen Antwort nicht im Gedächtnis steht. Verglichen wird die Präzision bei gleicher Abdeckung mit dem Weg „Suche plus Sprachmodell“. Dazu kommt die Korrektheit der Enthaltung: keine Ableitung genau dann, wenn kein Gold im Gedächtnis ist. Bewertet wird mit exakter Übereinstimmung. Ein Bewertungsmodell gilt nur als Zweitmaß.

**Falsifikator.** Die Präzision ist bei gleicher Abdeckung nicht höher. Oder die meisten Fehler entstehen beim Übersetzen der Frage in ein clingo-Ziel. Dann wird daraus ein eigenes Übersetzungsziel für das kleine Modell.

**Aufwand (Schätzung).** 3–4 Arbeitstage.

## IT-Betrieb: nur dort messen, wo Labels existieren oder sich erzeugen lassen

Die Literatur zum IT-Betrieb bestätigt die Erfahrung des Projekts mit den Zielen 14–16. **Jeder Benchmark für Ursachenanalyse mit Zahlen gewinnt seine Wahrheit durch gezielt eingespielte Fehler** (AIOpsLab, RCAEval, der neue Benchmark aus arXiv 2510.04711) oder aus internen Akten sehr großer Betreiber. Mehrere Arbeiten aus 2025–2026 zeigen außerdem, dass beliebte Benchmarks schon von trivialen Verfahren „gelöst“ werden. Ohne solche Untergrenzen bedeutet ein behaupteter Gewinn nichts. Ein gemessener Einsatz von ASP zur Prüfung von Infrastruktur-Fehlkonfigurationen wurde für 2023–2026 nicht gefunden.

### Kandidat 12: Rollout-Prüfung mit „unerreichbar“ als dritter, benannter Klasse

**Anderswo gemessen.** Bei Meta fängt das produktive Modell, eine logistische Regression, **18,7 % der schweren Störungen, wenn die riskantesten 5 % der Änderungen angehalten werden, 27,9 % bei 10 % und 84,6 % bei 50 %**. Laut Abstract ist dieses einfache Modell wegen „Robustheit und schnellen Trainings“ weiter im Einsatz ([arXiv 2410.06351](https://arxiv.org/abs/2410.06351); Abstract). Kapel et al. zeigen: Nur wenige Störungen verweisen ausdrücklich auf die auslösende Änderung, und wer unbeschriftete Änderungen verknüpft, erzeugt mehr Fehlalarme ([TU Delft](https://repository.tudelft.nl/record/uuid:53be214a-4e74-4c13-9aca-e9381e35b0fe); Abstract).

**Warum das Projekt dafür steht.** Ziel 14 schloss mit 12 von 51 markierten Läufen und 84,9 % Fehlalarmen. Die Rechercheunterlage nennt zusätzlich 95,8 % Verfehlungen, überwiegend bei Hosts, die ssh verweigern. Diese Zahl hat der Koordinator nicht bestätigt. **Schluss:** „Unerreichbar“ ist weder Erfolg noch Fehlschlag. Nach der Regel der vollständigen Fallunterscheidung (dreiwertig im Sinne von Kleenes Logik K3) ist es eine eigene, benannte Klasse und darf nicht als Verfehlung zählen.

**Test auf ungesehenen Daten.**
- **Einfrieren:** Die Regeln werden zum Stichtag eingefroren und mit Hash festgehalten, gebaut nur aus Rollouts vor dem Stichtag.
- **Testmenge:** alle Rollouts danach, also vorwärts gerichtet.
- **Bewertung:** „ok“ und „schlägt fehl“ zählen nur auf erreichbaren Hosts. Die Vorhersage der Erreichbarkeit wird getrennt mit Präzision und Recall bewertet.
- **Vergleichswerte:**
  - „gleiches Ergebnis wie beim letzten Lauf dieses Hosts“
  - „schlägt fehl, wenn das Monitoring vorher kritisch meldet“
  - die Anhaltekurve nach Meta

**Falsifikator** (Schwellen aus der Rechercheunterlage, in der Vorregistrierung festzulegen): Wenn 10 % der Host-Läufe angehalten werden, fangen die Regeln nicht mehr fehlschlagende erreichbare Läufe als „letzter Lauf“. Oder die Fehlalarme auf erreichbaren Hosts bleiben über 50 %.

**Aufwand (Schätzung).** 3–5 Arbeitstage plus Kalenderzeit, bis genug Rollouts gelaufen sind. Die Grundfehlerrate ist unbekannt, deshalb fehlt noch die Fallzahlplanung.

### Kandidat 13: Eingepflanzte Fehler messen den unbekannten Recall des Inventarabgleichs

**Anderswo gemessen.** Fehlerinjektion ist die Norm für Wahrheitsdaten, aber sie muss geprüft werden: **Von 9.152 eingespielten Fehlern blieben 1.430 gültige Fälle**, nämlich die mit sichtbarer Wirkung auf nutzernahe Kennzahlen ([arXiv 2510.04711](https://arxiv.org/abs/2510.04711); Abstract). Eine Studie zu Richtlinien-Code schlägt ein **gepaartes Maß** vor: Die Regel muss beim fehlerhaften Fall anschlagen und beim korrekten Gegenstück schweigen ([SBSeg 2025](https://sol.sbc.org.br/index.php/sbseg_estendido/article/download/44493/44256/); Suchauszug).

**Warum das Projekt dafür steht.** Die Präzision ist mit 82/88 bekannt, der Recall nicht. Das ist der billigste Weg, eine bekannte Lücke zu schließen.

**Test auf ungesehenen Daten.** Ein Skript, das der Regelautor nicht sieht, pflanzt bekannte Abweichungen in eine *Kopie* der Inventarexporte: falsche IP-Adresse, verwaiste VM, falscher Standort, Dublette, fehlender Monitoring-Eintrag. Zweite Achse: Die Regeln werden eingefroren, und die neuen Abweichungen des Folgemonats erhalten ein menschliches Urteil.

**Falsifikator.** Der Recall liegt in irgendeiner Fehlerklasse unter einer vorab festgelegten Schwelle; die Rechercheunterlage schlägt 0,9 vor. Oder die Präzision im Folgemonat liegt in einem vorab festgelegten Binomialtest signifikant unter 82/88.

**Aufwand (Schätzung).** 2–3 Arbeitstage, nur Prozessorzeit.

### Kandidat 14: Welche Änderung hat diese Störung ausgelöst?

**Anderswo gemessen.** MagmaScope (ByteDance) erreicht auf 55 echten Notfallstörungen **74,7 % unter den ersten 5 und 89,8 % unter den ersten 10** Kandidaten. Dafür ordnet es Änderungen erst billig vor (Zeit, Abhängigkeit, Wortähnlichkeit), danach wählt ein Sprachmodell ([ICSE 2026 SEIP](https://conf.researchr.org/details/icse-2026/icse-2026-software-engineering-in-practice/47/MagmaScope-Identifying-Root-Cause-Changes-for-Emergency-Incident-in-Large-Scale-Clou); Suchauszug, der Wert für den ersten Rang fehlt). Das Labelproblem beschreiben Kapel et al. (siehe Kandidat 12).

**Warum das Projekt dafür steht.** clingo kann Kandidaten aus Automatisierungsjobs, Inventaränderungen und Änderungen an Monitoring-Regeln über Zeitfenster, Host-Überlappung und Abhängigkeitskanten aus der Inventardatenbank ordnen. Das entspricht der Projektregel „was als Programm geht, ist Code; die KI bewertet nur“.

**Test auf ungesehenen Daten.** Die Labels werden erst gebaut: aus ausdrücklichen Verweisen in Tickets und aus einem blinden menschlichen Urteil über eine Zufallsstichprobe vergangener Störungen, abgegeben, bevor die Regeln sichtbar sind. Getrennt wird nach Störungsdatum. Gemessen werden Rang 1, die ersten 3 und der korrekt erklärte Fall „keine Änderung verantwortlich“ als benannte Klasse.

**Falsifikator.** Rang 1 schlägt „jüngste Änderung auf demselben Host“ nicht. Oder die Regeln erzwingen eine Änderung bei Störungen, die der Mensch als „keine Änderung“ beschriftet hat.

**Aufwand (Schätzung).** 5–8 Arbeitstage, davon ein großer Teil menschliches Beschriften.

### Kandidat 15: Alarme entlang der Inventartopologie gruppieren

**Anderswo gemessen.** COLA wendet zuerst Korrelationsregeln über Zeit und Ort an und gibt nur unsichere Paare an ein Sprachmodell. Das erreicht **F1 0,901–0,930** auf drei geschlossenen Datensätzen einer Produktions-Cloud ([arXiv 2403.06485](https://arxiv.org/abs/2403.06485v1); Abstract und Suchauszug).

**Warum das Projekt dafür steht.** Die Kanten VM → Host → Cluster → Standort und Dienst → Host liegen im Inventar. Das Muster „Regeln entscheiden die sicheren Fälle, das Modell nur die unsicheren“ ist die gemessene Form der Projektregel „Code statt KI“.

**Test auf ungesehenen Daten.** Die Regeln werden auf den Monaten 1 bis k eingefroren und auf den Monaten danach bewertet. Die Labels kommen aus bekannten Wartungsfenstern und Ausfällen mit dokumentiertem Auslöser sowie aus Quittierungen und zusammengelegten Tickets.

**Falsifikator.** Der paarweise F1-Wert schlägt eine reine Zeitfenster-Gruppierung gleicher Fensterlänge nicht um den vorab festgelegten Abstand. Oder es werden mehr unverbundene Alarme fälschlich zusammengelegt.

**Aufwand (Schätzung).** 4–6 Arbeitstage. Ob die Aufbewahrung von Alarmen und Wartungsakten den Rücktestzeitraum abdeckt, ist ungeprüft.

### Kandidat 16: Gezielt eingespielte Fehler machen Ziel 16 prüfbar

**Anderswo gemessen.** In AIOpsLab ist **die Wahrheit der eingespielte Fehler selbst**. Getestet wurden 7 funktionale Fehler, 2 über ein Chaos-Werkzeug und eine Kontrolle ohne Fehler. Gesamtgenauigkeit: Flash 59,32 %, ReAct 55,93 %, GPT-4 mit Shell 49,15 %. **Nur GPT-4 mit Shell erkannte die Kontrollen ohne Fehler korrekt als normal** ([arXiv 2501.06706](https://arxiv.org/html/2501.06706v1); Ergebnistabellen gelesen). Buljić zeigt einen Konstruktionsfehler in RCAEval: Fehler werden in nur 5 Dienste eingespielt, sichtbar sind aber 12–70. Ein Ranker, der die Telemetrie gar nicht ansieht, hat die Ursache in 99,7 % der Fälle unter den ersten 5. Das Graphmodell schlägt das flache um **0,003 (p = 0,844)** ([arXiv 2609.27069](https://arxiv.org/abs/2609.27069); Abstract, Titel vom Koordinator bestätigt). Auf vier beliebten Benchmarks halten einfache Regelverfahren mit dem Stand der Technik mit. Auf einem neuen, geprüften Benchmark erreichen 11 Modelle im Mittel **0,21** und bestenfalls 0,37 auf Rang 1 ([arXiv 2510.04711](https://arxiv.org/abs/2510.04711); Abstract). Zu arXiv 2607.13548: Der Koordinator hat Titel und Existenz bestätigt („How Far Can Root Cause Analysis Go on Real-World Telemetry Data?“). Die Notiz schreibt dem Paper Regeln zu, die aus geprüften Agentenspuren gewonnen wurden, mit einem Anstieg von 14,10 auf 35,90. Diese **Beschreibung und die Zahlen gelten als ungeprüft**, weil der Titel nicht offensichtlich dazu passt. Der Kandidat stützt sich deshalb nicht darauf.

**Warum das Projekt dafür steht.** Ziel 16 ist an 0 dokumentierten Ursachen gescheitert, nicht an fehlender Fähigkeit des Modells. Fehlerinjektion ist der Weg, den das ganze Feld für Wahrheitsdaten geht.

**Test auf ungesehenen Daten.**
- **Fehlerliste:** wird vor den Regeln geschrieben und eingefroren. Beispiele: Dienst stoppen, Platte füllen, DNS stören, ssh-Schlüssel entziehen, Port sperren, Paket entfernen.
- **Ablauf:** Eingespielt wird auf Test-VMs, mit **vielen verschiedenen Zielhosts** (das umgeht die Falle mit nur 5 Zielen) und mit Läufen ohne Fehler. Wer einspielt, schreibt nicht die Regeln.
- **Arme:**
  - clingo-Regeln allein
  - Regeln plus Erklärung durch ein Sprachmodell
  - Sprachmodell allein
  - Ranker, der die Telemetrie nicht ansieht

**Falsifikator.** Die Regeln schlagen auf Rang 1 den Ranker ohne Telemetrie nicht. Oder sie melden bei mehr als einem vorab festgelegten Anteil der Läufe ohne Fehler eine Ursache.

**Aufwand (Schätzung).** 8–15 Arbeitstage, dazu eine Testumgebung. Wie viele Fehler eine Umgebung mit zehn bis hundert VMs für einen belastbaren Vergleich braucht, hat keine gefundene Studie gemessen.

## Veröffentlichung: Im Januar 2027 öffnet sich nur ein passendes Fenster

Zum Stand 13.12.2026 haben alle Ausgaben des Jahres 2026 stattgefunden: BabyLM, NeSy, ICLP, KR, LPNMR, GermEval. Für BabyLM, NeSy (Conference on Neurosymbolic Learning and Reasoning), ICLP (International Conference on Logic Programming), KR (Knowledge Representation and Reasoning) und LPNMR (Logic Programming and Non-monotonic Reasoning) wurde noch kein Aufruf für 2027 gefunden.

### Kandidat 17: Das Arbeitsteilungs-Paper mit öffentlichen Vergleichswerten für NeSy 2027 und den BabyLM-Workshop 2027

**Anderswo festgelegt.** Für BabyLM gelten folgende Regeln ([arXiv 2602.20092v2](https://arxiv.org/html/2602.20092v2); über ein Auszugswerkzeug gelesen, Titel vom Koordinator bestätigt):
- **Workshop-Beiträge sind von den Trainingsgrenzen des Wettbewerbs ausgenommen.**
- Wettbewerbsbeiträge müssen Wortfolgen selbst bewerten und mit 10 bzw. 100 Millionen Wörtern auskommen, mit festen Zwischenständen.
- Löser und andere nicht-neuronale Bauteile **erwähnt der Aufruf nicht**.
- Werkzeuge, die „auf Sprache gelernt“ sind, zählen zum Wortbudget.

**Schluss:** Qwen3-Ergebnisse können daher keine Wettbewerbsbeiträge sein, nur Workshop-Papers. Ob clingo als nicht gelerntes Werkzeug erlaubt ist, können nur die Veranstalter bestätigen (Hypothese). Der NeSy-Aufruf 2026 nannte unter anderem „Studying and improving LLM reasoning with neurosymbolic methods“. Die Fristen 2026 lagen am 03.03. und am 16.06. ([NeSy 2026 CfP](https://groups.google.com/g/ML-news/c/fjFddCxV9s4); über ein Auszugswerkzeug gelesen).

**Warum das Projekt dafür steht.** Das Paper zu Ziel 10 ist heute bereinigt veröffentlicht. Laut Recherche fehlen für eine Annahme bei NeSy vor allem **Vergleiche mit fremden Grundlinien auf öffentlichen Benchmarks**, eine Trennung von Lesefehlern und Ableitungsfehlern und die Regelsuche auf zurückgehaltenen Regeln. Genau das liefern die Kandidaten 1, 2 und 5.

**Test.** Eine Veröffentlichung ist kein Experiment. Die Kernaussage des Papers wird durch die Falsifikatoren der Kandidaten 1 und 2 geprüft. Dazu kommt eine schriftliche Anfrage an die BabyLM-Veranstalter, ob ein Löser zur Trainingszeit zulässig ist.

**Falsifikator.** Scheitern die Kandidaten 1 und 2 an ihren Messlatten, trägt die Aussage „kleines Modell plus Löser schlägt größere Modelle“ nicht. Das Paper müsste sich dann auf Effizienz und Prüfbarkeit beschränken.

**Aufwand (Schätzung).** 5–10 Arbeitstage Schreiben, sobald die Zahlen der Kandidaten 1 und 2 vorliegen.

### Kandidat 18: Eine GermEval-Aufgabe 2027 „deutscher Text ↔ Antwortmengen“ vorschlagen

**Anderswo festgelegt.** KONVENS 2027, die Konferenz zur Verarbeitung natürlicher Sprache im deutschsprachigen Raum, findet vom 06. bis 09.09.2027 in Trier statt, mit GermEval-Aufgaben am 06.09. Vorschläge für Workshops, Tutorien und Wettbewerbsaufgaben sind **bis 24.01.2027** fällig, Benachrichtigung am 15.02.2027 ([LINGUIST List 37.4072](https://linguistlist.org/issues/37/4072/); nur Suchauszug). 2026 war ein Vorschlag bis zu 4 Seiten im ACL-Format lang, dazu ein Fragebogen ([KONVENS 2026](https://konvens2026.uni-hamburg.de/index.php/third-call-for-shared-task-proposals-germeval/); Suchauszug). GermEval 2026 war eine Aufgabe zu schädlichen Inhalten und passt nicht ([UHH](https://www.hcds.uni-hamburg.de/en/news/2026/20260303-germeval-konvens.html); Suchauszug).

**Warum das Projekt dafür steht.** Lesedaten (Ziel 1) und die deutsche Grammatik (Ziel 17) gibt es. Die Recherche fand keine deutsche Aufgabe „Logik ↔ Text“. Der Gleichheitstest der Antwortmengen in clingo ist ein deterministischer Bewerter, und neuronale Erzeuger können so einen nicht bieten.

**Test.** Ein Testteil, gebaut bevor irgendein System darauf abgestimmt wird. Die eigenen Systeme dienen als Grundlinie.

**Falsifikator (mein Vorschlag).** Erreicht ein schlichtes Vergleichssystem, etwa das untrainierte 4B-Modell mit einem Satz pro Aufruf, auf dem Testteil fast die Höchstwertung, ist die Aufgabe zu leicht und lohnt keinen Vorschlag. Dasselbe gilt, wenn die Übereinstimmung zwischen menschlichen Annotatoren beim Gold zu niedrig ist.

**Aufwand (Schätzung).** 6–10 Arbeitstage für Datensatz, Bewerter und Vorschlag. Dazu werden Mitveranstalter gebraucht. Das Fenster beträgt etwa sechs Wochen.

## Rangliste und Fristen bis Januar 2027

Die Rangliste wägt die Stärke der Belege gegen den Aufwand ab und bevorzugt Kandidaten, die ein heute blockiertes Ziel lösen. Sie ist meine Bewertung, kein Messergebnis.

| Rang | Kandidat | Warum vorn | Aufwand (Schätzung) |
|---|---|---|---|
| 1 | **Öffentlicher Faktenleser unter 2B plus clingo** (Kandidat 1) | Klare fremde Messlatte (64,4 / 43,0 / 40,39), keine gefundene Konkurrenz unter 2B, baut direkt auf den Zielen 1, 4 und 12 auf. Liefert die fehlenden Vergleichswerte für das Paper. Öffentliche Daten, also unter der Rahmenfreigabe. | 4–6 Tage, < 12 h Grafikkarte |
| 2 | **Zufälliges Zurückhalten als Label, danach Hinweisauswahl mit Enthaltung** (Kandidaten 7 und 8) | Löst das Labelproblem, an dem Ziel 7 steht. Die Lücke ist benannt: keine kontrafaktische Bewertung bei Agentengedächtnis gefunden. Der Rückhalte-Mechanismus existiert. | 6–10 Tage Code, Wochen Laufzeit |
| 3 | **IT-Betrieb mit vorhandenen Labels: Inventar-Recall mit eingepflanzten Fehlern, Rollout dreiwertig** (Kandidaten 13 und 12) | Am billigsten. Repariert genau die bekannten Schwächen der Ziele 14 und 15 (unbekannter Recall, „unerreichbar“ falsch gezählt). | 5–8 Tage, Prozessor |
| 4 | **Mechanismus des Bibliotheksschadens in Ziel 2** (Kandidat 5) | Erklärt einen vorhandenen Befund (18 gegen 15) mit drei messbaren Ursachen. Stützt sich auf Forgetgol und Cropper. Nur Prozessorzeit. | 2–4 Tage |
| 5 | **Was der Löser zurückmelden soll** (Kandidat 3) | Starker Kontrast in der Literatur (4,8 gegen 62,6 % Reparatur). Passt zur laufenden Experten-Iteration in Ziel 12. Liefert eine Entwurfsregel für alle kleinen Schleifen. | 3–5 Tage, Grafikkarte |

Knapp dahinter liegen drei Kandidaten. Kandidat 11 (belegte Antworten mit Enthaltung) gäbe dem Nutzer eine Entscheidungsgrundlage zum Einschalten von Ziel 13. Kandidat 2 (Gitterrätsel) ist die stärkste Schlagzeile, hängt aber am Datenzugang und am ungeklärten Umfang des Testsatzes. Kandidat 18 (GermEval) ist der einzige, dessen Frist im Januar liegt.

| Datum | Frist | Lesestand | Empfehlung |
|---|---|---|---|
| 04.01.2027 | ACL 2027 über ACL Rolling Review (ARR) | Seite über ein Auszugswerkzeug gelesen ([2027.aclweb.org](https://2027.aclweb.org/)) | Nicht empfohlen: zu nah, die öffentlichen Vergleichswerte fehlen noch |
| 04.01. / 11.01.2027 | IJCAI 2027, Zusammenfassung / volles Paper (23:59 „Anywhere on Earth“) | Seite über ein Auszugswerkzeug gelesen ([2027.ijcai.org](https://2027.ijcai.org/)) | Nicht empfohlen: zu nah, kein neurosymbolischer Sondertrack |
| 24.01.2027 | KONVENS 2027, Vorschläge für Workshops und Wettbewerbsaufgaben (GermEval) | Nur Suchauszug ([LINGUIST List](https://linguistlist.org/issues/37/4072/)) | **Einzige passende Januar-Frist** (Kandidat 18). Entscheidung bis Anfang Januar nötig, Mitveranstalter suchen |
| nicht ausgeschrieben | BabyLM 2027 | Kein Aufruf gefunden | Hypothese nach dem Muster von 2026: Aufruf Mitte Februar, Frist Mitte/Ende Juli 2027 |
| nicht ausgeschrieben | NeSy 2027 | Kein Aufruf gefunden | Hypothese nach dem Muster von 2026: Anfang März und Mitte Juni 2027 |
| nicht ausgeschrieben | ICLP 2027, KR 2027, LPNMR | Nicht gefunden | KR 2027 in Buenos Aires ist unbestätigt. LPNMR nächste Ausgabe vermutlich 2028 (Hypothese) |
| noch offen | ACL-2027-Workshops GEM (Generation, Evaluation and Metrics) und \*SEM | Workshop-Liste gelesen, Fristen fehlen | Möglicher Ort für Kandidat 6 (deutsche Prosa) |

## Schluss

Neu ist vor allem eine Einsicht über die Art der Hindernisse. Die blockierten Ziele 7, 14 und 16 sind an **fehlenden oder falsch gezählten Labels** gescheitert, nicht an der Fähigkeit des Modells. Die Literatur aller vier Felder löst dasselbe Problem auf dieselbe Weise: Sie erzeugt Wahrheit gezielt, durch eingespielte Fehler, zufälliges Zurückhalten oder eingepflanzte Abweichungen, und sie führt triviale Untergrenzen mit. Umgekehrt liegen die erreichten Ziele 1, 6, 12 und 13 genau auf den Achsen, die die Forschung als offen benennt. Dazu gehören ungesehene Formulierungen bei kleinen Modellen, Leser, die nur Fakten ausgeben, mit festem Regelprogramm, und die Vollständigkeit der Belegmenge statt der Relevanz des ersten Treffers. Was dem Projekt fehlt, ist also weniger neue Fähigkeit als **fremde Messbarkeit**: dieselben Stärken auf Daten zeigen, die andere schon gemessen haben.

Eine Folgerung reicht über die Rangliste hinaus. FOL-Proof zeigt, dass eine Rundreise-Prüfung von Übersetzungen schwach ist (balanciert 58–86 %). Das betrifft das Projekt direkt: Die Prosa der Philosophie-Pakete wird laut Beschreibung des Skills „philosophie“ per Rundreise geprüft. Ob Ziel 17 dasselbe tut, habe ich nicht nachgesehen. Als Kriterium für „richtig übersetzt“ sollte der **Gleichheitstest der Antwortmengen auf Testwelten** gelten, die Rundreise nur als Zusatzzeichen. Das ist eine kleine Änderung an der Messvorschrift. Sie entscheidet aber, ob der Satz „jede Aussage ist mit clingo prüfbar“ für die erzeugte Prosa im strengen Sinn gilt.
