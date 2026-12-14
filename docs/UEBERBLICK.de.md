# Überblick für den Nutzer: Wissen, Ziele und Entscheidungen (Stand 13.12.2026)

> Neu am 13.12.2026: [Abschnitt 00, drei neue Ziele Z18–Z20](#00-drei-neue-ziele-z18z20-13122026).
> Neu am 06.12.2026: [Abschnitt 0, die Ziele neu durchdekliniert](#0-die-ziele-neu-durchdekliniert-06122026).

Diese Seite fasst zusammen, was im Gespräch mit dem koordinierenden Claude erklärt wurde, damit es nachlesbar bleibt.
Jede Zahl nennt ihre Quelle (Commit, Dokument oder VI-Eintrag). Die Zieltabelle mit dem aktuellen Stand steht in
[GOALS.md](GOALS.md). Diese Seite erklärt die Hintergründe.

---

## 00. Drei neue Ziele Z18–Z20 (13.12.2026)

**Deine Entscheidung (13.12.2026, eingegangen vor 11:54:04 Uhr Ortszeit; gemessen ist nur der Zeitpunkt des Eintrags in GOALS.md, `date -u` 10:54:04 UTC):** „1, 2, 3 als Ziel mit aufnehmen. Aber Dokumentiere alles.“

**Woher die Ziele kommen.** Du hattest gefragt, was wir mit unserem gesammelten Wissen zusätzlich anfangen könnten. Vier Teilrecherchen
haben die Literatur von 2024 bis 2026 durchgesehen: kleine Modelle mit Löser, Gedächtnis für Agenten, Logik im IT-Betrieb, Konferenzen
und Benchmarks. Daraus entstand der Bericht [RESEARCH_NEW_GOALS_2026-12-13.de.md](RESEARCH_NEW_GOALS_2026-12-13.de.md) mit 18
Vorschlägen. Bei jedem steht, wie gründlich die Quelle gelesen wurde. Acht der zitierten arXiv-Nummern hat der Koordinator direkt bei
arXiv nachgeprüft; alle gibt es. Bei einer passt die Beschreibung nicht sicher zum Titel. Sie ist als ungeprüft markiert, und kein Ziel
stützt sich auf sie.

**Die Einsicht dahinter** (Lesart des Berichts, keine Messung): Die blockierten Ziele Z7, Z14 und Z16 sind an fehlenden oder falsch
gezählten Labels gescheitert, nicht am Modell. Die erreichten Ziele (Z1, Z6, Z12, Z13) liegen genau dort, wo die Literatur Lücken nennt,
es fehlen aber Vergleichswerte von anderen. Die drei neuen Ziele schließen beides.

| Ziel | Was es prüft | Fremde Messlatte bzw. Ausgangslage | Vorschlag für die Hürde (wird in der Vorregistrierung festgelegt) |
|---|---|---|---|
| **Z18** öffentliche Logik-Benchmarks | Ein Leser mit höchstens 1,7 Milliarden Parametern schreibt Fakten, clingo leitet ab, auf ProntoQA, ProverQA-hard und FOLIO | Ein feinjustiertes Qwen3-4B erreicht 64,4 / 43,0 / 40,39 % (arXiv 2601.09446, Tabelle 2). Unter 2 Milliarden Parametern wurde kein Ergebnis gefunden | Die untere Grenze des 95-%-Intervalls liegt über der 4B-Marke |
| **Z19** Hinweise kontrafaktisch messen | (a) Hinweise werden zufällig zurückgehalten und die Wahrscheinlichkeit dafür protokolliert. Daraus wird geschätzt, was ein Hinweis bewirkt, und das wird das Label für Z7. (b) Eine Auswahl von 0–4 Hinweisen, die auch „kein Hinweis“ sagen darf | Z7: Hinweise bringen +0,8 Punkte (Intervall −4,2 bis +7,2). Maschinell erzeugte Hinweise werden zu 0,3 % genutzt, die von Agenten zu 21,7 %. In der Literatur wurde keine solche Messung bei Agentengedächtnis gefunden | Die Schätzung und ein kleiner Online-Test zeigen in dieselbe Richtung. Mit weniger Hinweisen ist der Erfolg nicht schlechter |
| **Z20** IT-Betrieb mit erzeugten Labels | (a) Fehler werden in eine Kopie der Inventarexporte eingepflanzt; gemessen wird, wie viele der Abgleich findet. (b) Die Rollout-Prüfung bekommt drei Klassen: erlaubt, verboten, nicht erreichbar | Abgleich: Präzision 82/88, aber unbekannt, wie viel er übersieht. Rollout: 12 von 51 gemeldet, 84,9 % Fehlalarme. Eine gemessene ASP-Prüfung von Fehlkonfigurationen wurde in der Literatur nicht gefunden | (a) Mindestens 90 % gefunden in jeder Fehlerklasse. (b) Besser als die einfache Regel „wie beim letzten Lauf dieses Hosts“ |

**Wie es weitergeht.** Jedes Ziel beginnt mit Recherche und einem Entwurf der Vorregistrierung. Vor der Prüfung durch den Koordinator
läuft nichts.
- Z18 nutzt öffentliche Daten und fällt damit unter die Rahmenfreigabe.
- Z19 ändert den VI-Server. Das ist ein Release und geht deshalb zu dir.
- Z20 arbeitet nur mit Kopien. Interne Daten bleiben intern, und an Playbooks, NetBox und Produktivsystemen ändert sich nichts ohne dich.

Vorgeschlagene Zuständige:
- Z18: die Session, die Z1 betreut hat;
- Z19: die Session der VI-Entwicklung;
- Z20: die CentralStation-Session für den Abgleich und die Ansible-Session für die Rollout-Prüfung.

**Stand der übrigen Ziele seit dem 10.12.** Er steht im Statuslog von [GOALS.md](GOALS.md) unter dem 13.12. Kurz gefasst:
- Z1 ist erreicht und geschlossen (670 von 800).
- Das Fenster-Ergebnis von Z2 ist gültig, der Neulauf von B und P läuft.
- Für Z4 liest das ungeschulte 4B Satz für Satz alles, Stufe 4 läuft.
- Die Folgestudie zu Z12 wird ausgewertet.
- Z17 rechnet am Sonntag.
- Veröffentlicht am 13.12. um 11:14 Uhr.

**Stand der neuen Ziele am 13.12. mittags** (`date -u` 12:08:38 UTC, also 13:08 Uhr):

- **Z20a erreicht.**
  - Der Abgleich, der produktiv auf `/inventar` läuft, findet eingepflanzte Fehler: In 13 von 14 Klassen sind es 30 von 30, in einer
    29 von 30. Auf die Klassen, deren Regeln heute produktiv laufen, entfallen 208 von 209.
  - Falscher Standort und falsche Rolle werden nie gefunden, weil keine Regel dafür existiert.
  - Wichtig zum Lesen: Die Fehler stammen aus den Definitionen der Regeln selbst. Das zeigt, dass der Code auf seine Definitionen
    anspringt, nicht, wie viele echte Inventarfehler er findet.
  - Der eine Fehlgriff ist aus den Daten erklärt: Ein Host wurde einem zweiten NetBox-Eintrag mit gleichem Kurznamen zugeordnet, der
    auf „offline“ steht. Ob dafür eine neue Regel kommt, entscheidest du.
- **Z20b nicht erreicht, abgeschlossen** (deine Entscheidung: „ja, abschließen und dokumentieren“).
  - Die Rollout-Prüfung mit drei Klassen ist schlechter als die einfache Regel „wie beim letzten Lauf dieses Hosts“: 0,45 gegen 0,80
    (Intervall des Rückstands −0,52 bis −0,17, 29 Rollouts).
  - Die Testdaten kannte die Session schon, was die Prüfung begünstigt. Trotzdem verliert sie deutlich, deshalb braucht es keinen
    blinden Nachtest.
  - Den blinden Nachtest mit einem 5-Minuten-Zugriff auf die Kontrollknoten hatte ich verlangt, nicht du. Eine falsch gelesene
    Freigabe von mir hat zu einer einzigen lesenden Prüfung geführt; geschrieben wurde nichts.
- **Z18 vorbereitet.** Die Vorregistrierung ist eingefroren, alle drei Vorprüfungen sind bestanden, und das Paket für die 3070 ist
  geprüft.
  - Korrektur: Das 4B aus dem Paper übersetzt ebenfalls in Logik und lässt einen Beweiser ableiten; es antwortet nicht direkt.
  - Die Läufe warten auf deine Freigabe in der Z18-Session selbst.
- **Z4, Satz-für-Satz-Lesen, Stufe 4:** Das Zerlegen der Sätze hilft (109 statt 71 von 240 Welten fehlerfrei), reicht aber nicht für
  die Hürde. Nächster Schritt: ein trainierter Leser mit 0,6 Milliarden Parametern.
- **Z12-Folgestudie (3060):** Lernen aus eigenen geprüften Programmen schlägt gleich teures Training auf vorgegebenen Lösungen knapp.
  Mehr Trainingsschritte auf den vorgegebenen Lösungen wirken aber viel stärker. Die unabhängige Nachzählung läuft.
- **Z19:** Auftrag vergeben, noch kein Entwurf.

---

## 0. Die Ziele neu durchdekliniert (06.12.2026)

**Das Leitbild, wie du es am 06.12. beschrieben hast.**
- Zu jeder Handlung soll treffsicher nützlicher Kontext vorliegen. Dafür trainieren wir eine Mini-KI, die auf Symbolen lernt, was in
  welcher Situation nützlich ist.
- Statt eines großen Modells, das auf Masse setzt, entsteht ein kleines, effizientes Modell. Es denkt durch symbolische Regression
  logisch, ohne hunderte Milliarden Parameter.
- Die Sprache des Denkens ist clingo.
- Was gut und richtig ist, entscheidet die KI auf der Grundlage philosophischer Prinzipien.
- Deutsch und Englisch werden aus Logik formuliert, über Grammatikregeln in clingo.
- Am Ende steht eine spezialisierte KI, die clingo liest und schreibt, logisch schließt und das Ergebnis in Prosa sagt. Ihre
  Denkform ist das Symbol-clingo-Objekt.

**Acht Fähigkeiten und wo sie stehen.**

| Fähigkeit | Ziel | Stand 08.12. (Z7, Z17 und Denkform: 06.12.) |
|---|---|---|
| Kontext treffsicher wählen (Router) | Z7 | nicht erreicht: noch kein gültiges Label; Feedback-Plan (Sitzung 86) fast fertig |
| Text lesen als clingo-Fakten | Z1, Z13 | Z1 erreicht (11.12.): clingo mit einem Ersatzleser 670 von 800 neuen Fragen (83,75 %), Ziel 640; vorher bestenfalls 75,5 %; Z13-6 bestanden (4 Fehler auf 599) |
| clingo schreiben und darin denken | Z3, Z12 | Z3 und Z12 erreicht; bei unabhängig geschriebenen Sätzen schafft Z12 erst 71 bis 77 % |
| Regeln finden | Z2 | eingestellt: die Regelbibliothek hat der Suche nicht geholfen |
| Werte aus Philosophie | Z4 | kleines Modell: noch kein belastbarer Gewinn; Qwen4 liest die Testsätze fast fehlerfrei (09.12.), auch fremd geschriebene und längere Texte (11.12.); das ungeschulte Qwen3-4B auch, wenn es Satz für Satz liest (13.12.); Qwen3-1.7B hilft das Zerlegen der Sätze, reicht aber nicht (13.12.) |
| Prosa aus Logik, Deutsch und Englisch | **Z17, neu** | nur Bausteine; keine Arbeit weltweit erzeugt Deutsch aus ASP |
| klein und effizient | Nachtdestillation | Plan vor dem Training widerlegt: Der Lehrer kennt unsere Schreibweise nicht; ruht |
| Denkform clingo-Objekt | alle | `clingo_object`, vom Solver geprüfte Gedankengänge |

**Was die Recherche zeigt.**
- **Qwen:** Die kleinen Qwen3-Modelle (0,6B bis 14B) lernen logisches Denken nicht selbst durch bestärkendes Lernen, sondern
  durch Destillation von einem großen Lehrer. Bei 8B war das besser als bestärkendes Lernen und kostete ein Zehntel der
  Rechenzeit (Qwen3-Bericht, arXiv 2505.09388, Tabelle 21).
- **Bestärkendes Lernen mit prüfbarer Belohnung** schärft meist nur, was schon da ist (arXiv 2504.13837). Qwen-Modelle verbessern
  sich sogar mit Zufallsbelohnung (arXiv 2506.10947, nur die Zusammenfassung gelesen).
- **Kleine Modelle und ASP:** Ein feinjustiertes 2B-Modell schreibt ASP zu 89 % richtig, scheitert aber an umformulierten
  Aufgaben (LLASP, arXiv 2407.18723). Das ist dieselbe Schwäche wie bei Z12.
- **Unsere Nischen:** Kein Paper trainiert ein Modell bis 2B mit bestärkendem Lernen auf ASP, und keines erzeugt Deutsch aus ASP.

**Deine Entscheidungen vom 06.12.**
- **Z17 Prosa aus Logik ist ab jetzt ein Ziel:** erst Recherche und Vorregistrierung, dann ein Prototyp der Grammatik in clingo.
- **Modellgröße:** Qwen3-0.6B bleibt Standard, 1.7B ist als Vergleich zugelassen.
- **Z2:** Die laufende Prüfung wird zu Ende gebracht, dann im Internet recherchiert, warum eine Bibliothek die Suche verschlechtert,
  und erst danach das Ziel neu gefasst.
- **Trainingsweg nach dem Qwen-Vorbild im Kleinen:**
  1. Start mit vom Solver geprüften clingo-Gedankengängen;
  2. Destillation vom Lehrer;
  3. ein Pilot mit bestärkendem Lernen, bei dem clingo prüft, mit einem Arm mit Zufallsbelohnung als Kontrolle.
- **Feedback auch als Destillation, nicht nur als Belohnung:** Das große Modell, das den Kontext tatsächlich gelesen hat, gibt
  zurück:
  - wie nützlich jeder gezeigte Hinweis war, als abgestufte Verteilung;
  - was gefehlt hat;
  - warum, als clingo-Fakt.

  Das wird im Moment des Feedbacks trainingsfertig gespeichert, und der Router lernt es so, wie der Schüler in der
  Nachtdestillation die Verteilung des Lehrers lernt. Ob das besser ist, entscheidet allein der Gegentest auf den zufällig
  gezeigten Hinweisen.

Quellen und Lesestand: reports/Ziele und Weg einer kleinen clingo KI.md (im Heimatverzeichnis des Koordinators).

---

## 0a. Was der 07.12.2026 gebracht hat (vom Koordinator nachgezählt)

- **Z12 (Denken in clingo) ist erreicht.** Das kleine Modell (0,6B) übersetzt auch Aufgaben in nie gesehenen Formulierungen richtig in clingo:
  rund 94 % von 1.200 Aufgaben, in allen drei Läufen. Das Schließen selbst übernimmt der Solver; leitet das Modell allein her, schafft es bei
  Tiefe 7 nur 176 bis 244 von 600. Mit unabhängig geschriebenen Sätzen
  sinkt die Quote auf 71 bis 77 %: Das Modell versteht neue Formulierungen noch nicht allgemein. Die Fehler stecken in wenigen Sätzen.
- **Z2 (Regeln finden): Die Regelbibliothek schadet weiterhin.** Ohne sie schlägt die Suche das Vergleichsverfahren bei 23 von 40 Aufgaben, mit
  ihr je nach Fassung bei 14 bis 20. Ein zusätzlicher Baustein für verschachtelte Verneinungen
  schadet kaum, löst aber nur 9 von 40 solchen Fällen statt der nötigen 20.
- **Z7 (Hinweise der VI): Warum sie meist nicht passen.** 62 % der gezeigten Hinweise schreibt die VI selbst, und davon werden 0,3 % benutzt.
  Hinweise, die Agenten geschrieben haben, werden zu 22 % benutzt. Allgemeiner zu speichern ist nicht der Hebel. Über das Abschalten wird nach
  dem 13.12. entschieden.
- **Z1 (Lesen): Ziel verfehlt.** Auf 400 frischen Fragen sind 72,5 % richtig statt 80 %; die Schätzung von 81,3 % auf dem alten Fragensatz war zu
  optimistisch. Das größere Lehrermodell rettet 29 Fragen und verdirbt 28. Selbst die beste Wahl zwischen beiden Lesern käme nur auf 79,5 %.
- **Z13:** Die automatischen Regelantworten waren kurz eingeschaltet und sind wieder aus, bis jede Antwort auf Modellfehler geprüft wird.
- **Gestrichen:** der Lernversuch mit clingo als Prüfer. Es gab zu wenig Lernsignal, und Z12 ist auch ohne ihn erreicht.
- **Destillation:** Ein großes Modell kann einem kleinen nur dann Wahrscheinlichkeiten beibringen, wenn beide denselben Wortschatz haben. Qwen4 passt
  nicht zu Qwen3 und kann deshalb nur als Schreiber lehren, dessen Sätze ein Programm prüft.

## 0b. Stand 08.12.2026 (vom Koordinator nachgezählt)

- **Z4 (Werte): noch kein belastbarer Gewinn.** Das Training nur auf das Lesen bringt in einem von drei Läufen einen klaren Vorsprung (206 gegen 182
  von 320), in den anderen beiden keinen. Schon dasselbe Training noch einmal gestartet schwankt fast genauso stark (199 gegen 182). Auch
  gemeinsam kommen acht vorhandene Leser nur auf 69 von 160 Fällen: Die meisten Fehler machen sie gemeinsam.
  **Das größere Modell Qwen4 liest dieselben Fälle dagegen fast fehlerfrei, ganz ohne Training (09.12.):** 160 und 159 von je 160, unsere kleinen
  Modelle schaffen 22 bis 32. Es lag also am kleinen Modell, nicht an den Sätzen.
  **Auch Texte eines fremden Modells und längere Texte liest Qwen4 fast fehlerfrei (11.12., vorregistriert, vom Koordinator nachgezählt):**
  - Texte von OpenAIs Modell (über die Codex-Kommandozeile) mit 8 bis 22 Fakten: 159 von 159 exakt.
  - Bei etwa 40 Fakten je Text: 78 von 80, bei von Claude geschriebenen Texten 76 von 80.
  - Ob der Schreiber einen Unterschied macht, bleibt offen: Es gibt nur 6 abweichende Paare.
  - Ungeschulte kleine Modelle derselben Familie:
    - Qwen3-4B liest kurze, von Code erzeugte Texte an der Hürde (144 von 160). Bei den Texten des fremden Modells schafft es nur 133 von 159.
    - Qwen3-1.7B kommt auf 109 von 160.
    - Bei etwa 40 Fakten brechen beide ein, auf 32 bzw. 0 von 80.
  - Freier Text ohne nummerierte Sätze und von Menschen geschriebener Text sind weiter ungeprüft.
  - Was danach kommt, entscheidest du. Mein Vorschlag (Literatur in Artikel §5.46): ein eigener Aufruf je Satz für kleine Leser.
  Ergebnis: RESULTS_qread3s2.md.
  **Satz für Satz gelesen, erreicht das ungeschulte Qwen3-4B jede Hürde (13.12., vorregistriert, vom Koordinator zuerst ausgewertet):** So hast
  du es am 12.12. gewählt („3a“). Getestet wurde an 240 neuen Welten, jeweils als von Code erzeugter Text und als Text von OpenAIs Modell.
  - **Ein Aufruf je Satz statt des ganzen Textes:**
    - Qwen3-4B liest 468 von 478 Texten exakt, statt 341 mit dem ganzen Text.
    - Bei etwa 40 Fakten sind es 80 von 80 bei Code-Text und 71 von 79 beim fremden Modell; die Hürde liegt bei 68.
    - Der Einbruch von Stufe 2 lag bei 4B also an der Leseeinheit, nicht am Modell.
  - **Qwen3-1.7B wird besser (318 statt 150), bleibt beim fremden Modell aber weit unter der Hürde** (76 von 159 kurze, 2 von 79 lange Texte).
    - Von Code erzeugte Sätze liest es alle richtig.
    - Es scheitert an frei geschriebenen Sätzen mit zwei oder drei Fakten: 84 bis 93 % bzw. 57 bis 65 % richtig.
    - Warum die Quote von kurzen zu langen Texten fällt, obwohl jeder Aufruf nur einen Satz sieht, ist nicht gemessen.
  - **Abstimmen hilft nicht:** drei Lesungen je Satz, mit vertauschten Beispielen oder in Dreierfenstern, ohne Zufall beim Erzeugen.
    - Die Abstimmung über vertauschte Beispiele liegt nie über ihrer besten Einzellesung.
    - Die Abstimmung über Dreierfenster macht in beiden Modellen mehr richtige Sätze falsch als umgekehrt.
    - Der einfachste Weg, ein Aufruf je Satz, genügt für 4B.
  - **Eine benannte Abweichung:** Das Serverprotokoll des 1.7B-Laufs wurde gelöscht, bevor ich es gelesen hatte. Die Gültigkeit berührt das nicht:
    Alle Aufrufe wurden beantwortet, und die festgelegten Einstellungen hielten in jedem Block.
  - **Was danach kommt, entscheidest du.** Zum Beispiel ein trainierter 0.6B-Leser, der Satz für Satz liest.
  Ergebnis: RESULTS_qread3s3.md; Artikel §5.47 und F23.
  **Sätze mechanisch zerlegen hilft Qwen3-1.7B deutlich, bringt es aber nicht an die Hürde (13.12., vorregistriert, vom Koordinator zuerst
  ausgewertet, meine Auswertung Byte für Byte gleich):** So hast du es am 13.12. gewählt („5b“). Ein Programm ohne Sprachmodell zerlegt jeden Satz des
  fremden Modells in Teilsätze, die für sich stehen, und 1.7B liest jeden Teilsatz in einem eigenen Aufruf. Getestet an 240 neuen Welten, mit
  denselben Sätzen unzerlegt als Kontrolle im selben Lauf.
  - **Zerlegen hilft:** 109 statt 71 von 240 Texten exakt (Zufall praktisch ausgeschlossen, p = 0,00000045). Ausgelassene Fakten sinken von 515 auf 221.
  - **Aber keine Hürde fällt:** kurze Texte 97 von 160 (Hürde 136), lange 12 von 80 (Hürde 68). Je Satz sind es 94 % bzw. 90 % richtig; nötig wären etwa
    98 % bzw. 99 %.
  - **Die Lücke aus Stufe 3 ist kein Zufall der Ziehung:** Unzerlegt schafft 1.7B auf den neuen Texten wieder nur 70 von 160 und 1 von 80.
  - **Die Zahl der Fakten je Aufruf ist nur ein Teil der Ursache.** Ein Zwei-Fakten-Satz, sauber in zwei Ein-Fakt-Teile zerlegt, wird zu 92,8 % richtig
    gelesen. Sätze, die das fremde Modell selbst mit einem Fakt geschrieben hat, schafft 1.7B zu 99,7 %. Die Vorregistrierung deutet das als Hinweis
    auf die Wortwahl der Teilsätze; entschieden wird damit nichts. Am schlechtesten lesen sich Teile, die das Programm ergänzen musste (ein kopiertes
    Subjekt, ein Name statt „which“). Das ist eine **Vermutung**, nicht geprüft.
  - **Ein Fehler des Zerlegers auf neuen Daten:** In einem Satz (s4:L40:75) hat er eine Aufzählung von Hauptwörtern zerschnitten, die er ganz lassen
    sollte. Zwei weitere verlorene Sätze gehören zu einer schon bekannten Satzart. Der Zerleger blieb unverändert, die drei Fälle zählen gegen ihn.
  - **Was danach kommt:** Nach deiner Entscheidung 5b ist das der trainierte 0.6B-Leser, mit eigener Vorregistrierung. Vorher läuft nichts.
  Ergebnis: RESULTS_qread3s4.md.
- **Z4, qread3 Stufe 5 (trainierter 0.6B-Leser), Stand 13.12. 18:25 UTC: Schritt (a) endet ohne Trainingssatz. Die festgeschriebenen
  Untergrenzen sind mit diesem Schreiber nicht erreichbar.** Laufprotokoll: RECORD_qread3_stage5_q.md (Commit 51866bb5, lokal).
  - **Was gelaufen ist:**
    - Qwen4 hat von 12:54 bis 18:22 UTC Trainingstexte geschrieben.
    - Texte mit einem Faktum je Satz: von 1.000 Welten mit 10 Fakten bestanden 550, von 300 mit 20 Fakten 52, von 60 mit 40 Fakten keine.
    - Texte mit mehreren Fakten je Satz: 14 von 75 Welten bestanden.
    - Fast alle Fehlschläge: „nicht jedes Faktum genau einmal“.
  - **Warum gestoppt** (Nachtrag 2, Commit 023c6e06, vom Koordinator geprüft):
    - Verlangt sind 87,2 % Sätze mit zwei oder drei Fakten und 19,5 % mit drei. Der Bestand liegt bei 73,2 % bzw. 7,7 %.
    - Die neuen mehrfaktigen Texte bringen nur 83 % bzw. 8,5 %. Ein Mischanteil kann nie über den Anteil dessen steigen, was hinzukommt.
    - Bei 59 Sätzen ist das statistisch unsicher. Entscheidend ist deshalb zusätzlich die Zeit: Selbst wenn jeder neue Satz mehrere Fakten
      hätte, bräuchte es mindestens 6.776 Sätze, also rund 45 Stunden. Gebucht waren rund 26,5.
  - **Folgen:**
    - Es gibt keinen Trainingssatz, keine Prüfung und keine Stichprobe für Claude.
    - Die Untergrenzen werden nicht gesenkt.
    - Die Nacht von Montag auf Dienstag ist freigegeben.
    - Die Liste der 1.360 entschiedenen Welten ist festgehalten (sha a2393ec5…).
  - **Grenze für später:** Es gibt keinen Trainingstext mit 40 Fakten. Eine Teststufe mit 40 Fakten misst dann einen Leser, der solche Texte
    nie gesehen hat.
  - **Deine Entscheidung (Blatt Montag 09:00 UTC), drei Wege:**
    - **Schreibanweisung oder Prüfung verlangt das Zielverhältnis.** Wenig Code, neue Probe. Risiko: Die Ausbeute sinkt weiter.
    - **Ein Programm fügt geprüfte Sätze mechanisch zusammen** (Regel „Code statt KI“). Einige Stunden Code, kein Sprachserver. Risiko:
      schablonenhafte Sätze, deshalb braucht es eine Vergleichsgruppe.
    - **Den Strang hier beenden.**
  - Vorgeschichte: Am 13.12. um 12:49 UTC wurde die Vorregistrierung festgeschrieben (Commit 813e12e5). Der Koordinator hatte die Tests
    wiederholt: alle 106 bestanden. Nachtrag 1 (Commit 61e42c87) legte die Probeläufe und die Blockregel für die Nacht fest.
  - **Deine Entscheidung:** „ja, 1 war der 0,6B-Leser, direkt auf Qwen“. Damit wird direkt auf Qwen3-0.6B trainiert, als Ausnahme von „erst
    das kleine Modell“, wie bei Z1 am 10.12.
  - **Was trainiert wird:** ein LoRA-Adapter, der einen Satz liest und seine Fakten ausgibt.
    - Die Trainingstexte schreibt Qwen4, ergänzt um Claudes alte Texte aus Stufe 2.
    - Geprüft wird auf frischen Texten von gpt-6.1-sol, also einem fremden Schreiber.
    - Ein zweiter Arm bekommt zusätzlich die alten gpt-Texte. Er zeigt, ob es am Schreiber liegt oder am Leser.
    - Fünf bzw. drei Läufe mit verschiedenen Seeds, weil derselbe Bausatz in kit42 einmal 55 und einmal 105 von 160 Aufgaben schaffte.
  - **Beim Programmieren gefunden:**
    - Die vom Programm erzeugten Ein-Fakt-Sätze (T) sind gestrichen. Die Regel „mindestens so viele Mehr-Fakt-Sätze wie im Test“ lässt
      höchstens 12,8 % Ein-Fakt-Sätze zu, und die alten Texte liegen schon darüber (Claude 27 %, gpt 13–15 %).
    - Die Regel gilt jetzt kumulativ: zwei oder drei Fakten mindestens 87,2 %, drei Fakten mindestens 19,5 %.
  - **Stand der Programme:** 106 Tests grün, Trockenziehung reproduzierbar (vi-mcp-sr 111b3d0e).
  - **Als Nächstes:** nichts, bis du am Montag entschieden hast (siehe oben). Die 3060 wird für diesen Strang nicht gebraucht.
- **Z12 (Denken in clingo): abwechslungsreichere Sätze helfen stark, machen aber einen Satz kaputt.** Die Prüfsätze schrieb ein fremdes Modell. Mit den
  neuen Trainingssätzen scheitern im ersten Versuch nur noch 4 von 1.000 Aufgaben, ohne sie 114. Dafür liest das Modell jetzt einen Satz für „A oder B“
  fast immer als „erst A, dann B“: In einem älteren Schutztest löst es nur noch 397 statt 566 von 600 Aufgaben. Bisher ist das ein einziger Lauf,
  und geprüft sind nur die fünf Satzarten, für die es neue Trainingssätze gab. Ursache ist das Wort „wherever“, das in den neuen Sätzen fast nur bei
  „erst A, dann B“ vorkam. Eine reparierte Fassung ist geplant.
- **Z1 (Lesen) geht weiter.** Der Weg über das größere Lehrermodell ist beendet. Neu ist ein zweites kleines Modell, das nur gefragt wird, wenn das
  Programm nicht weiterkommt. An 1.200 schon benutzten Fragen steigt die Zahl der richtigen Antworten von 889 auf 920, ohne dass eine verloren geht.
  **An 800 neuen Fragen sind es 604 statt 589 (75,5 % statt 73,6 %): besser, aber das Ziel von 640 ist verfehlt.** Das Training des zweiten Modells
  brachte dabei nichts, untrainiert schafft es 607. Schwach sind die Fragen, bei denen man zwei Angaben verketten muss (53 bis 57 % richtig).
  Von den 196 falschen Antworten sind 67 Lesefehler, bei 64 liegt es an der Musterlösung oder der Schreibweise, bei 41 am Text, bei 24 an der Ableitung.
  **Auch der letzte Verbesserungsvorschlag fällt weg (09.12.):** Das kleine Modell sollte aus eigenen, automatisch korrigierten Fehlern lernen. In der
  Vorprüfung waren aber 17 von 100 Korrekturen selbst falsch, erlaubt waren 10.
  **Z1 ist erreicht (11.12., vorregistriert, vom Koordinator nachgezählt).** Neu ist ein Ersatzleser. Er liest die Antwort direkt aus dem Text
  und schreibt keine Fakten. Er springt nur ein, wo clingo keine Antwort findet oder die Prüfung einen gelesenen Fakt verworfen hat.
  - An 800 neuen Fragen sind 670 richtig (83,75 %), mit clingo allein 639. Das Ziel war 640.
  - Gegenprobe: Ersetzt man ebenso viele Antworten zufällig, bleibt es bei 639. Es kommt also darauf an, wo der Ersatzleser einspringt.
  - 79 der 800 Antworten stammen vom Ersatzleser, und clingo prüft sie nicht. Diesen Aufbau hast du am 11.12. gewählt („1a“).
  - Der Ersatzleser allein käme auf 681. Nach deiner Regel vom 09.12. zählt er allein aber nicht.
  - Grenzen:
    - Der Leser bekommt nur die beiden passenden Absätze, keine ablenkenden.
    - Es ist ein einziger frischer Fragensatz.
    - Die Regel, wann er einspringt, entstand an schon benutzten Fragen.
  - Zwei andere Ansätze vom selben Tag sind gescheitert: gezieltes Nachlesen eines fehlenden Fakts und ein Modell, das unter clingos
    Antworten die richtige auswählt.
  Ergebnis: RESULT_Z1_F.md (Zweig z1-levers); Artikel zur Arbeitsteilung §2.12.
- **Z13 (Regelantworten):** Der Schutz gegen Modellfehler ist geprüft und verändert die Antworten nicht messbar. Eingeschaltet wird erst nach deiner
  Entscheidung. Von 374 echten Suchanfragen einer Woche ohne Stichwort passte keine eindeutig zu unseren Regeln, 6 blieben unklar. Die Erkennung wird
  deshalb nicht erweitert. Nachzählen lässt sich das nicht, und die Anfragen kamen fast nur von KI-Sitzungen.
- **Destillation: Der Plan ist widerlegt, bevor ein Schüler trainiert wurde.** Das Lehrermodell kennt unsere Schreibweise nicht. Ein Schüler, der ihm
  wie geplant folgt, würde fast keinen Übungstext richtig schreiben (38 von 117.616). Außerdem waren nur 135.000 der 245.000 Texte verschieden.
- **Z2 (Regeln finden) ist eingestellt.** Die Regelbibliothek hat der Suche nicht geholfen.

## 1. Trainiertes Wissen und RAG: technisch

**In einem Satz:** Bei trainiertem Wissen steckt der Fakt in den Gewichten des Modells. Bei RAG liegt er als Text in der VI und wird
erst zur Frage gesucht und in den Prompt gelegt.

### Trainiertes Wissen (Fine-Tuning, z. B. LoRA)

- **Speicherort:** Gradientenabstieg verändert die Gewichte so, dass das Modell die Fakten der Trainingstexte wahrscheinlicher
  erzeugt. Bei LoRA sind das kleine Zusatzmatrizen (run 3: etwa 10 Mio. Parameter, 40 MB Datei).
- **Abruf:** Das Modell erzeugt die Antwort aus den Parametern. Es gibt keinen Nachschlagevorgang und keine Quelle, auf die man zeigen kann.
- **Ändern und löschen:** nur durch neues Training. Einen einzelnen Fakt gezielt entfernen geht nicht.
- **Typischer Fehler:** Das Modell weiß nicht, was es nicht weiß. Der trainierte run 3 hat sich nie enthalten und hat Hosts und IPs
  erfunden.
- **Gemessen:** Wissensprobe mit 60 Fragen zu trainierten Dokumenten: Basis 0 richtig, run 3 7 richtig und 9 teilweise
  (FINETUNING_PAPER, run 3).

### RAG (so arbeitet die VI)

- **Speicherort:** Als Textobjekt in der VI-Datenbank, mit Quelle, Sichtbarkeit und Änderungshistorie. Das Modell bleibt unverändert.
- **Abruf:** `vi_recall` sucht zur Frage:
  - Volltextsuche (BM25) und Bedeutungssuche (Embedding bge-m3) laufen parallel;
  - Rank Fusion führt beide Listen zusammen;
  - ein Cross-Encoder sortiert die besten Treffer neu;
  - die Treffer kommen in den Prompt, und das Modell liest sie dort.
- **Ändern und löschen:** sofort. `vi_learn` legt an; ein Löschen hinterlässt einen Grabstein. Rechte gelten pro Objekt.
- **Typische Fehler:**
  - Die Suche findet das Richtige nicht. Bei Zwei-Schritt-Fragen standen beide Seiten nur in 6,4 % der Fälle unter den ersten 4
    Treffern (Z6).
  - Das kleine Modell liest den gefundenen Text falsch (Fehlbindungen in Z5).
- **Kosten:** pro Frage Embedding und Reranking, zurzeit 2–6 s. Kein Training.

### Dazwischen: der kNN-Speicher (Z11)

- **Funktionsweise:** Das Modell bleibt eingefroren. Daneben liegt ein Speicher aus „Zustand → nächstes Token“. Bei jedem Token mischt
  das Modell seine Vorhersage mit den nächsten Nachbarn aus dem Speicher.
- **Vorteile:** ändern und vergessen ohne Training; die Herkunft ist ablesbar.
- **Nachteil:** Er arbeitet nur auf Token-Ebene und versteht keine Dokumente.

### Direkter Vergleich (Z11, 297 Fragen, blinde Bewerter)

| Weg | richtig | teilweise | falsch |
|---|---|---|---|
| ohne Wissen | 5 | 17 | 275 |
| LoRA (trainiert) | 42 | 41 | 214 |
| kNN-Speicher | 44 | 41 | 212 |
| **RAG** | **161** | 80 | 56 |

Quelle: Z11-Sekundärsatz, nachgezählt am 23.11.2026; siehe [GOALS.md](GOALS.md), Statuslog Z11.

**Folge:** Entscheidung des Nutzers vom 24.11.2026 (VI insight:b04c8df5): Die VI bezieht ihr Wissen weiter über RAG, nicht über
Fine-Tuning und nicht über den kNN-Speicher.

**Merksatz:** Training verändert, *wie* das Modell denkt und formuliert. RAG bestimmt, *was* es zur Frage vor Augen hat. Fakten
gehören in die VI; Fähigkeiten (lesen, übersetzen, Format, Pflichten) gehören ins Training.

---

## 2. Wie wir den Unterschied überbrücken

Mehr Fakten passen kaum ins kleine Modell (LoRA 42 von 297). Der Engpass liegt woanders: im **Finden**, im **richtigen Lesen** und im
**Eingestehen von Nichtwissen**. Deshalb vier Wege:

1. **Das Modell trainieren, gefundene Texte richtig zu lesen.** Trainiert wird mit Frage, gefundenen Absätzen samt Störabsätzen und
   richtiger Antwort mit Beleg. Das Modell lernt, Störabsätze zu ignorieren, nicht die Fakten selbst.
   - Literatur: RAFT, Zhang et al. 2024, arXiv 2403.10131. Aus dem Gedächtnis zitiert und noch nicht im Volltext geprüft.
   - Bei uns: In I1 entschied ein fremder Absatz 8 falsche Antworten; in Z5 waren beide Verluste Fehlbindungen. Passt zu Z1 und Z8.
2. **Auf „weiß ich nicht“ trainieren.** Ohne Beleg soll das Modell „unbekannt“ sagen, statt zu raten.
   - Literatur: Gekhman et al. 2024, arXiv 2405.05904 (Training auf neue Fakten fördert Erfindungen). Aus dem Gedächtnis zitiert.
   - Bei uns: Die Philosophie-Saat (Z4) unterscheidet geprüfte und ungeprüfte Quellen. I3′ testet das an echten Quellen.
3. **Die Suche verbessern, nicht das Modell.**
   - Z6: „Anker + Sprung“ findet beide Seiten zu 81,1 % statt 6,4 %. ~~Der Einbau in vi-mcp 0.72.0 läuft.~~ **Korrektur
     01.12.2026:** 0.72.0 ist seit 26.11.2026 veröffentlicht und eingespielt, die Suche steht auf „auto → an“ (VI insight:977d7ec0);
     offen ist nur noch die 7-Tage-Beobachtung der Hinweisnutzung.
   - Später: Das Modell lernt, gute Suchanfragen an die VI zu stellen. Daten dafür sammelt vi-mcp schon (`search_questions`).
4. **Wissen in prüfbare Fakten übersetzen.** Der Reader macht aus dem Text clingo-Fakten mit Quelle, und clingo leitet ab. So ist
   genau prüfbar, worauf eine Antwort beruht: I1 zeigt, dass 97,2 % der richtigen Antworten nur auf Belegabsätzen beruhen.

**Was nach Messung nicht hilft:**

- Fakten per LoRA einspeisen.
- Den kNN-Speicher zu RAG mischen. Beim alten Gewicht schadet das (20 statt 161 richtig); beim abgestimmten Gewicht gibt es keinen
  Vorteil gegenüber RAG allein (Vorzeichentest 2:7, p 0,18; Z11 A4).

---

## 3. Ist die symbolische Variante schon in der VI?

**Teilweise.**

| Teil | Stand | Beleg |
|---|---|---|
| `vi_logic`: clingo über Objekte, Hashtags und Kanten; das Server-LLM schreibt das Programm; vierwertige Antworten | **in Produktion** | Produktionskopie 13.11.2026: 15 von 16 Beziehungsfragen exakt, mit Suche allein 2 von 16 (vi-mcp README, „Logic over the memory“; PAPER.md §5.6) |
| `clingo-object` (Python-Paket), Philosophie-Pakete, `vi_machine` | in Produktion | vi-mcp README |
| **Reader:** Seiten-*Inhalt* → clingo-Fakten mit Quelle | **nur Forschung** | Z1 (83,75 % mit Ersatzleser, 11.12.; vorher 75,5 %), Z8 RAG-1c |
| Symbolischer Antwortweg mit Herkunftsnachweis | **nur Forschung** | I1 (97,2 %), I2 |
| Faktenblock vor der AIKB-Antwort (Z5) | **verworfen** am 24.11.2026 | SUMMARY_Z5; kein inhaltlicher Gewinn |

**Geplant (Entscheidung 25.11.2026, VI insight:11b3df70):**

- Die VI antwortet weiter per RAG und bekommt eine **symbolische Herkunftsprüfung**.
- Der Reader macht aus den gefundenen Absätzen Fakten mit Quelle; clingo zeigt, welche Absätze die Antwort tragen.
- Hängt eine Antwort an einem fremden Absatz oder an keinem, wird sie markiert.
- Eine Session (7a) schreibt den Plan „I4“ mit Architektur und einer Messung an echten VI-Fragen vor jedem Bau.
- Gebaut wird erst nach weiterer Freigabe.

**Plan I4** (25.11.2026, vi-mcp Branch z11-integration f93fd7b, docs/PLAN_I4_VI_SYMBOLIC.md):

- **Wichtige Tatsache:** Die VI schreibt keine Antworten selbst. `vi_recall` liefert Treffer, und der aufrufende Agent antwortet.
  Eine Prüfung braucht also dessen Antwort.
- **Empfehlung: C + B.**
  - **C:** Der Reader liest Fakten pro Objekt offline, beim Import oder im Schlafzyklus. Die Fakten erben Sichtbarkeit und
    Löschung vom Objekt.
  - **B:** Ein eigenes Werkzeug `vi_verify(Frage, Antwort, zitierte Objekte)` liefert eines von vier Urteilen:
    gestützt (mit Absatz) / nicht gestützt / beruht auf anderer Entität / nicht prüfbar.
- **Messung vor dem Bau:**
  - Fragen: echte VI-Fragen aus Z5 (178 und 118), dazu die Zwei-Schritt-Fragen aus Z6.
  - Vergleich gegen drei Basislinien: RAG ohne Prüfung, Stringvergleich, Selbstprüfung per LLM.
  - Gebaut wird nur, wenn die Prüfung beide aktiven Basislinien schlägt, ohne mehr Fehlalarme, und eine Mindestreichweite
    erreicht (Vorschlag: 30 %).
- **Risiken:** geringe Reichweite des Readers (Z5: 14–49 von ~120), Lesefehler werden zu Fehlalarmen, die vermutete Fehlmaskierung
  (zuerst prüfen), Bewerter aus derselben Modellfamilie.
- **Aufwand:** Messung etwa 2 Session-Tage plus 2–3 GPU-Stunden. Der Bau danach etwa 7–10 Session-Tage.

**Ergebnis der Messung I4M** (25.11.2026, z11-integration 8b76749; Entscheidung nach Vorabplan: **nicht bauen**).
Datenbasis: 115 Antworten von Claude-Agenten auf echte VI-Fragen, zweifach blind bewertet:

- richtig: 65
- falsch: 14
- enthalten: 35
- strittig: 1

| Prüfung | falsche Antworten erkannt | Fehlalarme bei richtigen |
|---|---|---|
| symbolisch | 6 von 14 | 28 von 65 |
| Stringvergleich | 7 von 14 | 27 von 65 |
| LLM-Selbstprüfung | 2 von 14 | 2 von 65 |

- **Reichweite:** 32,6 %, über der Schwelle von 30 %. Trotzdem schlägt die symbolische Prüfung keine der beiden anderen.
- **Ursache (nachträglich, erkundend):** In 21 der 28 Fehlalarme stand der richtige Wert sehr wohl in den gelesenen Fakten. Die
  Prüfung scheitert daran, die frei formulierte Antwort mit dem Fakt abzugleichen: Umschreibung oder anderes Format, z. B.
  „Fr. X Hr. Y“ gegen „Frau X und Herr Y“.
- **Folgerung:** Der Engpass ist der Abgleich zwischen Antwort und Fakt. Weder Reichweite noch Reader sind es in erster Linie.
- **Stand für die VI:**
  - Exakt ist die Herkunftsprüfung dort, wo die Antwort aus den Fakten abgeleitet wird (I1).
  - Für frei formulierte Agentenantworten ist heute keine der drei Prüfungen einsatzreif.

---

## 4. Z2 im Detail: Regeln finden (symbolische Regression)

- **Aufgabe:** Eine kleine Welt aus Fakten plus das gewünschte Ergebnis, z. B. „welche Bücher sind überfällig“. Gesucht ist die
  clingo-Regel, die es erzeugt und auch auf neuen Welten stimmt.
  - Gemessen wird, wie viele Auswertungen ein Suchverfahren bis zur ersten geprüft exakten Regel braucht.
  - Die Testaufgaben schreibt jeweils ein unabhängiger Autor-Agent, blind.
- **Suchverfahren:**
  - **gp2** (genetische Programmierung): schnelle Startphase; löst einfache Aufgaben oft in 1–6 Versuchen.
  - **binder-G** (baut Regeln systematisch auf): bei manchen schweren Aufgaben um Größenordnungen schneller (394 statt 13.170
    Auswertungen), bei einfachen langsamer.
- **Ziel:** bei ≥ 35 von 40 blinden Aufgaben weniger Auswertungen als gp2.
- **Bisher:**
  - binder-G allein scheiterte zweimal (g8e: 14 weniger / 18 mehr / 8 gleich; p 0,59). Damit endet der Ansatz; gp2 bleibt
    Regelfinder.
  - Das Portfolio „gp2-Startphase, dann binder“ (P2) ist auf g8f signifikant besser als gp2 (Holm-p 0,0094; sr-binder 3977b57). Das
    Ergebnis hängt aber an einer Auslegung des Vorabplans (fb414bb).
  - 35/40 ist mit diesen beiden Verfahren nicht erreichbar: Selbst die nachträglich beste Wahl je Lauf schafft 21/40. Sechs Aufgaben
    löst keines.
- **Neu: ein Sprachmodell als Vorschlagender, clingo prüft.**
  - **T1:** Löst qwen3.8 als Lehrer Aufgaben, an denen beide Verfahren scheitern? Ab 2 solchen Aufgaben folgt Destillation.
    ~~Abschluss am 25.11.2026 abends.~~ **Korrektur 01.12.2026:** Ein T1-Endergebnis ist nicht eingetragen; der Strang ging in die
    Regel-Induktion (Logik-Kern Stufe 3) und L1S3 über, Ergebnisse in Abschnitt 7j.
  - **L1:** Das 0,6B-Modell lernt, in einer Schleife mit clingo vorzuschlagen und nach Gegenbeispielen zu reparieren. Die Daten
    sind gebaut (79.592 Zeilen). Training erst nach Freigabe mit dem T1-Ergebnis.

## 5. Z9 im Detail: Wörter als Symbole (W-Lab)

- **Frage:** Lernt ein von Grund auf trainiertes Kleinmodell die Bedeutung eines Wortes aus dem Gebrauch, oder nur den Namen
  auswendig? Daten: Wiktionary-Bedeutungen mit Beispielsätzen, Englisch und Deutsch.
- **Test:** Zu einer nie gesehenen Bedeutung vier Erklärungen zur Auswahl; Zufall ist 0,25.
- **WG1 (erreicht):** Englisch 0,453, Deutsch 0,345. Mit vertauschten Symbolen fällt der Wert auf Zufall (0,254): Das Modell nutzt
  die Bedeutung, nicht die Form.
- **WG2 (deutsche Beugung):** Hypothesen 1–3 halten; Hypothese 4 ist nicht bestätigt (p 0,051). Der Nachtest WG2-X zeigt: Der
  Unterschied kommt von der Darstellung der Testfragen (p 0,005), nicht vom Training (p 0,44).
- **WG3** (~~läuft~~ **Korrektur 01.12.2026: am 25.11.2026 auf Ihre Entscheidung beendet, 1.493 von 2.000 Datensätzen**, VI
  insight:294fdf74, 5a1dbb3f)**:** qwen27b schrieb als Lehrer je fünf neue deutsche Beispielsätze pro Bedeutung. Das Kleinmodell lernt damit und
  wird auf echten, zurückgehaltenen Sätzen getestet. Verlängert, bis 2.000 Datensätze erreicht sind, längstens bis 26.11.2026 06:00
  UTC; danach Arm L.
- Paper: W_LAB_PAPER.md §14–16.

## 6. Z6: wie die Erkenntnis angewendet wird

- **Ergebnis:** Nennt eine Frage einen Hostnamen, findet „Seite mit diesem Namen im Titel, dann die dort erwähnten Hosts“ beide
  nötigen Seiten zu 81,1 % statt 6,4 % (PREREG_Z6 2e846bb).
- **Lehre aus Z5:** Leichter finden bringt noch keinen inhaltlichen Gewinn. Gemessen werden muss, ob Antworten besser werden.
- **Umsetzung (freigegeben 25.11.2026):**
  1. vi-mcp 0.72.0 mit Schalter (Standard: aus), mit Sichtbarkeitsprüfung und höchstens 1–2 Sprungseiten vor den normalen Treffern.
  2. Offline-Prüfung mit Vorabplan, gepaart auf derselben Produktionskopie: Schalter aus gegen an, mit demselben Fragenkatalog
     (`eval/recall.json`).
  3. Danach im Betrieb messen, ob Agenten die Treffer öfter nutzen.
- **Stand 25.11.2026 16:38 UTC (Entwicklungsmessung, laut Session vi-mcp-86, nicht nachgezählt):**
  - Messaufbau: 826 Z6-Fragen auf einer privaten Kopie der Produktions-VI (Branch search-anchor 11c44cf); 748 Fragen
    (90,6 %) bekommen einen Anker.
  - „beide Seiten unter den ersten 4 Treffern“:

    | Verfahren | Trefferquote |
    |---|---|
    | heutige Suche | 14,4 % |
    | Anker + 1 Sprung | 83,8 % |
    | Anker + 2 Sprünge | 84,3 % |
    | Anker + 5 Sprünge | 84,9 % |

  - Fast der ganze Gewinn kommt mit dem ersten Sprung.
  - Nächster Schritt: die Zahl der Sprünge auf der Entwicklungshälfte von `recall.json` festlegen, dann die Freigabeprüfung
    (Gate) auf der anderen Hälfte. `recall.json` wurde mit Freigabe des Nutzers bereitgestellt (16:41 UTC, sha 1d49bd16…).
- **Entscheidung 25.11.2026: Z6 schaltet sich automatisch scharf.** Standard in vi-mcp 0.72.0 ist `search_anchor = auto`.
  - Der Anker ist genau dann an, wenn die eingefrorene Offline-Prüfung bestanden ist. Dafür muss both@4 auf den
    Z6-Fragen steigen, und die Quote richtiger erster Treffer (Hit@1) bei den normalen Fragen darf nicht sinken.
  - Den Zustand zeigt vi-mcp beim Start und in `vi_stats` an.
  - `off` in der Konfiguration plus Neustart schaltet den Anker sofort ab.
  - Erledigt ist Z6 erst, wenn die Startzeile in Produktion „auto → on“ zeigt und sieben Tage Nutzungszahlen vorliegen
    (VI `open:z6-switch-on`).

---

## 6b. Z1 geparkt (25.11.2026, abends)

- **Z1** (das 0,6B-Modell soll Fakten zuverlässiger lesen) hat zweimal nach Vorabplan ein **NO-GO**:
  - Schritt 0: Stichproben des Kleinmodells erfassen 9 von 42 übersehenen Fakten.
  - Schritt 0b: Das 8B-Lehrermodell erfasst 16 von 42 (38,1 %, gefordert ≥ 50 %) und macht 5 von 100 richtigen
    Antworten kaputt (erlaubt ≤ 3). Ergebnisdatei step0b_result.json, sha f85f990c…, vom Koordinator geprüft;
    Commit 842d5d8.
- **Entscheidung des Nutzers:** Z1 ruht, bis S1 ein Ergebnis hat. S1 prüft, ob das große Modell hinter /qwen27b
  (rund 177 Milliarden Parameter, nicht 27 B) Texte in einzelne getypte Fakten zerlegen kann. Danach wird neu entschieden,
  ob es als Lehrer für Z1 getestet wird.

---

## 6c. Z4: Ergebnis und Einsatz (26.11.2026)

- **Synthetische Welten** (Paper FINETUNING §4a, built-for 90f6fe4/bb37871): Das 0,6B-Modell wendet die
  Kollektiv-Philosophie auf ungesehene Formulierungen an, über zwei Seeds stabil. Ein Beispiel ist der „Speaking for“-Teil:
  110/110 in Lauf 34 und Seed 43, 101/110 in Lauf 35. Der Einbruch von Lauf 35 war Zufall durch Seed oder GPU.
- **Echte Quellen (I3′, 321 Fälle):** Das Modell allein trifft 245 von 321 Urteilen ganz (76,3 %) und verfehlt damit die
  80-%-Schwelle. Die Fakten liest es aber fast immer richtig (298 von 321); es scheitert beim Herleiten der Pflichten,
  vor allem bei drei ungeprüften Quellen (24 von 83).
- **Modell liest, Solver leitet her** (nachträglich, nicht vorab geplant, vom Koordinator nachgerechnet): 315 von 321
  (98,1 %).
- **Entscheidung des Nutzers:** Z4 wird genau so eingesetzt. Das Modell liest Aussage und Quellen, clingo
  (`vi_philosophy`, kollektiv) leitet Urteil und Pflichten ab. Das Urteil darf nur verschärfen (als Hypothese markieren,
  Prüfpflicht), nie freigeben.
  - Vorher kommt eine eigene Prüfung auf frischen Fällen mit eingefrorenem Vorabplan (Session 7a).
  - Danach baut vi-mcp-86 den Belegprüfer ein, mit dem Schalter „auto“ wie bei Z6.
  - kit37 ist zurückgestellt.
- **Prüfung auf frischen Fällen (I5, Teil P: 600 Fälle in freier Prosa, 26.11.2026): nicht bestanden.**
  - „Modell liest, Solver leitet her“ trifft 45 von 600 (7,5 %); die vorab festgelegte Schwelle war 580 von 600.
    Das ist nicht besser als die einfachen Vergleiche (immer die häufigste Antwort: 67, Modell allein: 48).
    Vom Koordinator mit dem Scorer der Session nachgerechnet: identisch.
  - Ursache (nachträglich, entscheidet nichts): Das Modell liest Autor, „geprüft“ und Titel fast immer richtig, aber
    Quellensätze in freier Prosa nicht. Im Training stand die Quellenart wörtlich im Satz, das Modell kopiert das Wort.
    Die 98 % aus I3′ galten also für Sätze nahe an den Trainingsvorlagen, nicht für freie Sprache.
  - Folge: Der Weg über freien Text bleibt aus; der Belegprüfer wird **nicht** auf dieser Grundlage eingebaut. Der
    strukturierte Weg (Quellenart und Prüfstatus kommen vom Host, kein Modell) ist davon nicht betroffen.
  - Für das Paper heißt das: Die Arbeitsteilung Modell/Solver ist stark, solange das Modell nur lesen muss, was es im
    Training in dieser Form gesehen hat. Das Lesen freier Prosa ist der Engpass.
  - Teile H und T werden berichtet, entscheiden aber nichts mehr. **Teil H** (300 Fälle aus zurückgehaltenen
    Satzvorlagen, in denen die Quellenart als Wort steht): 293 von 300 (97,7 %), vom Koordinator nachgerechnet. Das
    bestätigt die Erklärung: Steht das Wort im Satz, liest das Modell richtig; in freier Prosa nicht.
    **Teil T** (300 Fälle aus Trainingsvorlagen): 292 von 300 (97,3 %), nachgerechnet. I5 ist damit abgeschlossen.
- **Wie es weitergeht (I6, nach Recherche, Entscheidungen des Nutzers vom 26.11.2026):**
  - Die Literatur zeigt dasselbe Muster wie I5: Modelle, die auf Vorlagen trainiert sind, übertragen schlecht auf
    natürliche Sprache (SCAN, COGS, CFQ, Herzig & Berant: rund 9 Punkte Verlust schon durch den Sprachstil). Kein
    Ansatz erreicht 95 % außerhalb der Vorlagen.
  - Zuerst wird gemessen, ob der Prosa-Weg überhaupt gebraucht wird: einmal zählen, wie das Feld „Quelle“ im heutigen
    Wissen geschrieben ist (A1, auf einer Kopie der Datenbank), später zählt der Server bei jedem Aufruf mit (A2).
  - Liegt der Anteil „nur Prosa“ sicher unter 5 %, wird der Prosa-Weg gestrichen. Sonst wird zuerst ein großes Modell
    als Leser ohne Training getestet (C), erst danach ein neues Kit (B).
  - **Ergebnis A1:** 297 von 5.032 Quellenangaben sind „nur Prosa“ (5,9 %, obere Grenze 6,5 %). Das liegt nicht sicher
    unter 5 %, also entscheidet erst A2. Eine Stichprobe zeigt: Fast alle diese Angaben nennen Skript, Rechner und Zeit,
    nur nicht in maschinenlesbarer Form; wirklich unbelegt war 1 von 25. Die Datenbank-Kopie ist gelöscht.
  - **Zweite Recherche** (wie lernt ein kleiner Leser freie Prosa?): Die Quellenart steht in jedem Prosa-Satz, das
    Modell ordnet nur die Wörter nicht zu (vermutlich eine Wortschatz-Lücke). Aussichtsreich laut Literatur:
    Paraphrasen der Vorlagen mit Rückprüf-Filter (AutoQA), ein großes Modell beschriftet echte Texte für den kleinen
    (UniversalNER), Quellenarten als Eingabe mit Gegenbeispielen (GLiNER), oder ein großes Modell schreibt Prosa in die
    bekannte Satzform um. Keiner dieser Wege ist für unseren Fall belegt.
  - **Entscheidungen:** A2 darf eine Stichprobe echter Prosa-Texte behalten (intern, nur auf dem Forschungsrechner,
    danach gelöscht). Falls der Prosa-Weg nötig bleibt: erst großes Modell als Leser oder Umschreiber (C/B4), erst
    danach ein neues Kit (B).

---

## 7. Entscheidungen vom 25.11.2026 (Abschlusstag)

- Ergebnisse kommen ins jeweils passende **bestehende** Paper; ein neues nur, wenn keins existiert. Zuordnung:
  - DIVISION_OF_LABOUR_PAPER: Z1, Z2, Z3, Z8, Z12 (zugleich das BabyLM-Paper Z10)
  - FINETUNING_PAPER: Z4, Z11
  - W_LAB_PAPER: Z9
  - vi-mcp PAPER.md: Z5, Z6, Z7
- **Z1:** geht weiter (Probelauf mit Stichproben des Readers).
- **Z3:** Neuer Ansatz Z3-G (Dekodierung nur aus gegebenen Fakten) ohne Gewinn (0,7273 gegen 0,7270). Danach **pausiert**: Das Lesen
  einer gegebenen Regel übernimmt clingo; das testet Z12 Arm G.
- **Z4:** Recherche, dann Schritt 0 (run 35, Seed 43) und kit36 freigegeben.
- **Z6:** Einbau als vi-mcp 0.72.0 freigegeben.
- **Z7:** Kopie der Produktionsdatenbank freigegeben. Befund: Der AUC-Sprung kommt von Ausfällen beim LLM-Anbieter von CentralStation
  (HTTP 402 „insufficient credits“, 405), nicht vom Nutzen der Hinweise.
- **Z11:** integriert die Erkenntnisse aus Z1 und Z4 (I1, I2 erledigt; I3′ heute Nacht auf der 3060; Plan I4).
- **Z12 neu: „Denken in clingo“.** S0: Das untrainierte 0,6B löst in Prosa 16/100, mit clingo-Schleife 5/100. S1 Teil A
  (Kleinmodell) läuft auf der 3060; Teil B (Qwen) folgt auf der 3070 ab 27.11.
- **Z5 und Z11 geschlossen** am 24.11.2026.

## 7a. Symbol, Token und Klassifizierung des Wissens

**Ist ein Symbol ein Token, aus dem der nächste Token berechnet wird?** Im Sprachmodell ja. In clingo nein. Genau dieser Unterschied
ist der Kern der Arbeitsteilung.

- **Im Sprachmodell:**
  - Ein Symbol wird zu einem oder mehreren Tokens; `pve_host` zerfällt meist in Teilwörter. Jedes Token wird zu einem Vektor.
  - Aus allen vorherigen Tokens berechnet das Modell eine Wahrscheinlichkeitsverteilung über das nächste Token.
  - Die Bedeutung eines Symbols steckt nur darin, in welchen Zusammenhängen es vorkam. Z9 zeigt, dass das trägt: Bedeutung aus dem
    Gebrauch 0,453 gegen Zufall 0,25; vertauscht man die Symbole, fällt der Wert auf Zufall.
  - Die Wahl ist aber immer nur wahrscheinlich. Z3-G zeigt die Folge: Das Modell wählt die falsche Zielentität, bevor es den Schritt
    schreibt.
- **In clingo:**
  - Ein Symbol ist eine diskrete Identität ohne Wahrscheinlichkeit.
  - Abgeleitet wird mit Regeln, exakt und unabhängig von der Reihenfolge. Es gibt kein „nächstes Token“.
  - Gleiche Fakten und Regeln ergeben immer dasselbe Ergebnis, mit einer nachvollziehbaren Herleitung.
- **Arbeitsteilung:** Das Modell erzeugt die Symbole (lesen, übersetzen); clingo rechnet mit ihnen. Wie zuverlässig die Übersetzung
  ist, entscheidet über alles Weitere. Deshalb messen Z1 (Lesen) und Z12 (Programm schreiben) genau diese Stelle.

**Muss das Wissen weiter klassifiziert werden?** Ja, aber gemeint ist Typisierung mehr als neue Klassen.

- **Typen:** I4M scheiterte am Abgleich: „Fr. X Hr. Y“ gegen „Frau X und Herr Y“ (21 von 28 Fehlalarmen). Z5 verlor an
  Typbindungen (eine Stadt als Pfad) und an „zuletzt“ (fehlende Zeitangabe).
- **Was fehlt:**
  - Werttypen je Beziehung: Person, Liste von Personen, IP, Datum, Pfad;
  - eine kanonische Schreibweise je Typ;
  - feste Kennungen für Entitäten, damit „host1“ und „host1.example.org“ dasselbe Symbol sind;
  - Zeitstempel an zeitabhängigen Fakten.
- **Wirkung:** Erst dann sind Fakten und Antworten vergleichbar, und ein Modell kann lernen, *in* dieses Schema zu übersetzen. Ein
  festes, getyptes Ziel lässt sich trainieren und prüfen; freie Prosa nicht.

**Zusätzliche Symbole für die symbolische Regression:**

- Die Regelsuche kombiniert vorhandene Prädikate.
- Fehlt ein Zwischenbegriff, etwa „überfällig“ als Hilfsprädikat, muss er erfunden werden (predicate invention).
- Die Phase-0-Messung zu Hilfsprädikaten (hp) zeigt eine Obergrenze: Mit passenden Hilfsprädikaten aus einem Orakel löst binder-G2
  5 von 9 Aufgaben. Engpass ist dabei der Speicher, nicht die Idee.
- Neue Symbole lernen heißt also zweierlei:
  - das Modell lernt, ein vorhandenes Symbol aus Text zu erkennen (Z1, Z9);
  - die Suche lernt, nützliche neue Symbole zu bilden, und gibt sie als benannte, geprüfte Prädikate in die Bibliothek.

**Plan: typisiertes Faktenschema** (25.11.2026, vi-facts 144d2f2, nur lokal, weil interne Beispiele):

- **Beziehungen:** 21 typisierte Beziehungen, je mit Werttyp und Kardinalität. Das Sammelfeld „value“ wird aufgelöst; heute stecken
  dort 50 % von 6.001 gelesenen Fakten.
- **Kanonische Formen in festem Code**, nicht im Sprachmodell:
  - Hosts als FQDN (RFC 1034/1035);
  - IPv4/IPv6/CIDR (RFC 5952/4632);
  - Datum mit Genauigkeit (RFC 3339, Wikidata-Stil);
  - Personen ohne Anrede, eine Liste wird zu einem Fakt je Person.
- **Entitäten und Zeit:** Entitäts-IDs mit Aliasen; Gültigkeitszeiten ohne erfundene Zeitangaben.
- **Prüfschicht in clingo:** Sie liefert für jeden Kandidaten „ok“ oder „bad mit Grund“. Am 25.11. geprüft:
  - G051 („Stadt als Pfad“) wird abgewiesen;
  - G059 liefert das neueste Datum;
  - ein Standortkonflikt wird benannt.
- **Lehrer qwen3.8:** liest Seiten ins Schema. Abgewiesene Zeilen gehen einmal mit Begründung zurück; nur gültige Fakten werden
  Trainingszeilen. Das ist getrennt vom BabyLM-Weg, dort gilt höchstens 9B (Qwen3-8B).
- **Freigegeben (25.11.2026): Normalisierer und S0.** S0 bewertet I4M mit typisiertem Abgleich neu, ohne GPU und ohne Lehrer.
  Weiter geht es nur, wenn die Fehlalarme von 28 auf höchstens 10 von 65 sinken, bei mindestens 6 von 14 erkannten Fehlern.
  S1–S3 mit qwen3.8 brauchen eine eigene Freigabe.
- **Ergebnis S0** (25.11.2026, vi-facts 54bc243, Vorabplan c6339dc): **Schwelle verfehlt**, der Plan endet wie festgelegt.
  - Fehlalarme bleiben bei 28/65; erkannt werden 6/14.
  - Der typisierte Abgleich ändert kein einziges Urteil: Die Prüfdatei ist byteidentisch mit der aus I4M (sha c5e23a5b…, vom
    Koordinator geprüft).
  - **Ursache:** Die heutigen Lesungen von Qwen3-8B sind keine atomaren Fakten. Sie stecken Werte in ungetypte Textbrocken, und gegen
    einen Brocken kann kein Wertvergleich treffen, egal wie kanonisch.
  - Selbst die großzügigste nachträgliche Variante kippt nur 12 der 28 Fehlalarme.
  - **Folgerung:** Der Engpass liegt vor dem Abgleich, beim Lesen. Nur ein Reader, der atomare getypte Fakten schreibt, kann das ändern.
    Genau das würde S1 mit qwen3.8 testen; das braucht eine neue Entscheidung.
- **Entscheidung 25.11.2026:** S1 freigegeben (Pilot: qwen3.8 liest atomare getypte Fakten, etwa 1 h auf /qwen27b). Bedingungen:
  - Recherche und eingefrorener Vorabplan vor allen Daten;
  - dieselben Prüfungen wie S0, nur der Reader wechselt;
  - Lastgrenze auf /qwen27b: höchstens 2 parallele Anfragen über alle Sessions zusammen.
  - Durchführung: Session 60.

## 7a′. Schlaf-Ablation (Z7, 26.11.2026)

(Korrektur 01.12.2026: Diese Überschrift trug bisher dieselbe Nummer „7a“ wie der Abschnitt davor; die Abschnitte stehen in der
Reihenfolge ihres Entstehens, nicht ihrer Buchstaben.)

- Frage: Was trägt der Schlaf der VI zur Suche bei? Gemessen auf einer Kopie der Produktion, Vorabplan eingefroren.
- **Produkte des Schlafs** (473 Berichte, Reflexionen, Lösungen) entfernt: kein einziges Suchergebnis ändert sich.
- **Vergessen:** nicht prüfbar. Der Speicher ist erst 18 Tage alt, das Vergessen greift frühestens nach 30 Tagen (ab 08.12.).
- **Zusammenlegen** ähnlicher Einträge (Kosinus ≥ 0,95): **schadet**. Trefferquote 42,8 → 38,8 % (1 gewonnen, 13 verloren,
  p = 0,002; vom Koordinator nachgerechnet), Zwei-Host-Fragen 82 → 0 %. Grund: Doku-Seiten verschiedener Hosts folgen
  derselben Vorlage und sehen sich im Vektorraum fast gleich.
- **Folgerung:** Der Schlaf bleibt, wie er ist. Er markiert Duplikate nur und legt sie nie allein wegen Ähnlichkeit zusammen.
- Paper: vi-mcp PAPER.md §4.9 (Zweig paper-sleep bc642c1, lokal). Alle Datenbank-Kopien sind gelöscht.

## 7c. Z13: Modell liest, ASP schlussfolgert über VI-Objekte (neu, 26.11.2026)

- **Idee:** Die Suche wählt wenige hundert Kandidaten aus; deren Tags und Kanten werden ohne Modell zu clingo-Fakten. Das
  Modell übersetzt nur die Frage in ein Ziel, clingo leitet die Antwort mit Begründung her, das Modell formuliert sie.
- **Warum:** Laut Literatur hilft „Modell liest, ASP schlussfolgert" vor allem kleinen Modellen (STAR); clingo selbst
  taugt nicht als Suchmaschine über den ganzen Bestand (Grounding wächst zu schnell). Unsere eigenen Zahlen: Stimmen die
  Fakten, stimmt das Urteil fast immer (I3′ 315/321); der Engpass ist das Lesen von Prosa (I5 45/600) — hier entfällt
  es weitgehend, weil Tags und Kanten schon Fakten sind.
- **Erster Test:** die Zwei-Host-Fragen aus Z6, gegen den heutigen Anker, mit eingefrorenem Vorabplan. Session 40.

## 7d. clingo im Betrieb: Z14–Z16 (neu, 26.11.2026)

Entscheidung des Nutzers: drei Anwendungen, jede als eigener Strang. Gemeinsam: erst die Regeln sammeln und vom Nutzer
bestätigen lassen, dann ein Prüfer, der nur liest, gemessen an vergangenen Fällen, die nicht zum Regelbau benutzt wurden.
Jeder Befund kommt mit Begründung; nichts wird an den Systemen geändert.
- **Z14 Rollout-Prüfung** (Session session-18): die festen Ansible-Regeln (z. B. bestimmte Playbooks nie auf den
  DMZ-Zeitservern, ESXi-Hosts sind kein Ziel, Tag `no-ansible`) als clingo-Regeln vor jedem Rollout.
- **Z15 Inventar-Abgleich** (Session 7a): NetBox, Proxmox, Monitoring, vCenter und das Ansible-Inventar als
  Fakten; Regeln finden Lücken und Widersprüche.
- **Z16 Störungs-Kandidaten** (Session session-90): Alarme und Abhängigkeiten als Fakten; Regeln nennen mögliche
  Ursachen mit Herleitung — als Hypothese, nie als Ursache aus bloßer Nachbarschaft.

## 7b. L1, zweiter Versuch: Regelprogramme vom Lehrer, Modell von null (26.11.2026)

- **Lehrer:** qwen3.8 schreibt Regelprogramme (Modus A); clingo prüft jedes. Probe am Tag: 20 von 75 gültig, etwa 90 pro
  Stunde; ab 21:00 UTC läuft der Lehrer nachts. Er schreibt selten Rekursion (1 von 20 gültigen); das wird je Nacht berichtet
  und ist als Grenze benannt (Nachtrag 4).
- **Öffentliche Daten (Entscheidungen des Nutzers):**
  - Geprüft wurden LLASP (keine Lizenz für die Daten, nicht nutzbar), Prolog aus The Pile (ohne Lizenzen, nicht nutzbar),
    GSM8K-Prolog (passt nicht) und The Stack v1/v2.
  - Genutzt wird **The Stack v1 dedup**, Prolog-Teil, nur freizügige Lizenzen. Der Nutzer hat die Freigabe selbst
    akzeptiert. Übrig bleiben nur 469 Abschnitte, die sich in unsere Notation übersetzen lassen. Der Nutzer behält trotzdem
    den Vortrainings-Arm DP (10 Seeds), um zu messen, ob echter Code hilft.
  - **Popper-Aufgaben** (MIT) kommen als reiner Test dazu, nie ins Training: echte Regel-Lernaufgaben, die nicht vom
    Lehrer stammen.
  - Nachtrag 2 ist eingefroren (sr-binder d47749b, vom Koordinator geprüft). Wird je etwas daraus veröffentlicht, müssen
    Quellen und Lizenzen in einer NOTICE-Datei stehen.

## 7e. Ergebnisse vom 27./28.11.2026 (alle vom Koordinator nachgezählt, wo nicht anders vermerkt)

- **Z13 bestanden.** 844 von 844 Fragen richtig in ein Ziel übersetzt, 0 falsche Antworten, jedes „unbekannt“ begründet;
  so gut wie der Z6-Anker (691 = 691). Grenze: einfache Nachschlagefragen — es zeigt eine verlustfreie Kette, nicht dass Regeln
  das Ranking schlagen. Paper: vi-mcp PAPER.md §5.10.
- **Z13-2 Entwicklung** (Fragen, bei denen Regeln etwas bringen): clingo 193/193 richtig, das große Modell als Leser auf
  denselben Seiten 142/193 (+26,4 Punkte). Mit einem 7-mal kleineren Modell ist der Gewinn genauso groß (+28,1). Die Schwäche
  des kleinen Modells ist die Übersetzung der Frage (falscher Hostname); Änderung 8 beschränkt die Namen auf die Frage.
  Vorabplan in Prüfung, Test folgt.
- **Z12 Teil B** (Qwen3-0.6B, Programm schreiben gegen direkte Antwort): Programm schreiben gewinnt klar (Tiefe 7: 524 gegen
  300 von 600, in allen Seeds). Aber das Modell schrieb nur ab, weil die Aufgabe jede Regel nannte; die meisten richtigen
  direkten Antworten hatten eine falsche Herleitung. Nächste Stufe S2 lässt wirklich formalisieren (freigegeben; Pilot 28.11.).
  Nebenbei gefunden und behoben: die Batch-Halbierung bei „Speicher voll“ hielt den alten Speicher fest (PyTorch-FAQ), und
  Windows lagerte GPU-Speicher still in den Arbeitsspeicher aus.
- **Z14 Rollout-Prüfung:** 12 von 51 alten Rollouts markiert. Fund: host-b wurde am 07.11. von einem filebeat-Lauf auf
  ansible-host-1 verändert, gegen die Regel vom 13.10. Zu viele Fehlalarme (85 %, meist die Hypervisor-Regel) und Lücken (96 %,
  Hosts ohne ssh-Zugang) — vier Regelentscheidungen offen.
- **Z15 Inventar-Abgleich:** nach drei Runden 82 von 88 Befunden echt; eingebaut in CentralStation (`/inventar`).
- **Z16 Störungs-Kandidaten:** nicht messbar — keine einzige prüfbare Ursache (die 12 dokumentierten Störungen haben keine
  CheckMK-Alarme, die 30 beschrifteten keinen Beleg). Folge: Ursache-Feld in CentralStation; neue Messung ab 15 erfassten Ursachen.
- **vi-bench B1:** LongMemEval: VI 85,2 % (0.71.2 = 0.72.0), voller Kontext auf 60 Fragen 86,7 % (kein Unterschied
  nachweisbar). LoCoMo: der volle Kontext schlägt die VI um 9,1 F1-Punkte — fast nur, weil die Suche die Belege nicht
  findet. B8 prüft jetzt, ob Nachbar-Sätze oder mehr Treffer das schließen.
- **vi-bench B5:** die kollektiv-Anweisung meldet echte Widersprüche (30 → 93 %), verwechselt aber Aktualisierungen mit
  Widersprüchen (93,5 → 52 %). B7 prüft Markierungen „ersetzt / aktuell / Widerspruch“ in der VI.
- **Z4 / I5 / I6:** freie Prosa 45/600 (gescheitert), Vorlagen 293/300 und 292/300; Prosa-Anteil in der VI 5,9 %, die Entscheidung
  fällt mit der Zählung A2.
- **Betrieb:** Lange Prompts auf /qwen27b bremsen die Ausgabe anderer Nutzer um das 5–10-fache (Hypothese, zeitliche Deckung);
  seitdem höchstens ein langer Prompt gleichzeitig.

## 7f. Ergebnisse und Entscheidungen vom 28.11.2026 (Vormittag, vom Koordinator nachgezählt)

- **vi-bench B8 Stufe 1:** Liefert die Suche zu jedem der 10 besten Treffer den Satz davor und danach mit (N10), findet sie
  77,4 % der Belege statt 70,6 % — so viel wie 50 Treffer (77,2 %). Bei Einzelschritt-Fragen +7,7 Punkte. Grund: Die Frage passt
  zu einer Hälfte eines Wortwechsels, der Beleg steht in der anderen (in allen 48 Fällen spricht dort die andere Person). Bei
  Mehrschritt-Fragen nur +2,2 Punkte: Die fehlenden Belege liegen meist in Gesprächen, die die Suche gar nicht trifft.
- **B9 (geplant, noch nicht eingefroren):** erst Treffer aus mehreren Gesprächen, dann Nachbarn. Weil die Idee aus einem Blick auf
  dieselben LoCoMo-Daten stammt, zählt sie dort nur als Erkundung; bestätigt wird auf ungesehenen LongMemEval-Fragen (M 253,
  S 169), bei gleich vielen Runden. Freigegeben: 844 Suchen nachts/am Wochenende; die Lesestufe ist nicht freigegeben.
- **CT-S2 Probelauf:** wieder zu leicht (mid 295/300, hard 291/300; Ziel 40–70 %). Ursache im Code: Jede Regel wird mit
  Variablen wörtlich vorgelesen, das Modell schreibt ab. **Korrektur (28.11., nach Volltext-Lektüre):** Zuerst stand hier
  „RuleTaker, CLUTRR, FLD: schwer wird es durch den Abstand zwischen Text und Formel“. Für FLD stimmt das nicht: Dort spielt
  sprachliche Vielfalt keine Rolle (Tabelle 8: 61,6 gegen 61,8), schwer machen Ablenker und komplexe Formeln. RuleTaker und
  CLUTRR zeigen Paraphrase-Lücken nur bei aufgabentrainierten Modellen, keines der drei misst das Übersetzen in Klauseln. Die
  Ursache im eigenen Code gilt unabhängig davon. Entscheidung: zuerst C2 (Regeln als Prosa, Ziel nur als Erreichbarkeit). Die 3060 kalibriert
  parallel die Schrittzahl des kleinen Modells (A2-cal, 8 Läufe, ohne Wertung).
- **Z13-2 S_small** neu gelaufen (193/193 Zeilen); vorläufig 190 richtig, 0 falsch, 3 Enthaltungen (laut Session). Endwertung nach dem 27B-Lauf.

**Daraus abgeleitet und am 28.11. vergeben:**
1. Nachbar-Sätze bzw. ganzer Wortwechsel als vi-mcp-Suchoption, erst hinter einem Offline-Gate (86, für 0.74.0).
2. Prüfen, ob die Z13-Fragen und die Philosophie-Trainingssätze ebenso wörtliche Vorlagen sind (40, 7a).
3. **Neue feste Regel:** Vor jedem Einfrieren eines Versuchs mit trainiertem Arm läuft ein nicht gewerteter Probelauf für
   Schwierigkeit und Schrittzahl. Solche Läufe hängen nicht am Einfrieren und füllen GPU-Lücken.
4. Regeln, die aus denselben Daten abgeleitet sind, gelten als Erkundung, bis neue Fälle sie bestätigen (Z15: n < 10).
5. Jeder 3060-Lauf überwacht den Windows-Speicherüberlauf und bricht dabei ab (63.745 s statt 2.099 s gemessen).

## 7g. Bericht: Recherche, symbolische Regression und clingo (28.11.2026)

Ein eigener Bericht steht in [BERICHT_RECHERCHE_SR_CLINGO.de.md](BERICHT_RECHERCHE_SR_CLINGO.de.md). Er behandelt die
Rettung der Router-Gewichte und die Ursache des L1S2-Scheiterns.
- **Router:** Heute nicht zu retten. Der Engpass sind die Labels: 58 statt der nötigen 100 gemischten Aktionen. Trainingsfreie
  Ranker schlagen die heutige Reihenfolge nicht.
- **L1S2:** Der Formatbruch erklärt die ungültigen Programme, nicht das Scheitern. Der Engpass ist der Vorschlagsgeber.
  Nächster Schritt ist die symbolische Suche (Popper/binder).
- **clingo als Planungswerkzeug:** Es verhinderte einen falschen Schritt und erzwang „erst messen“. Eine falsche Annahme hat
  erst die Messung korrigiert.
- **Symbolische Regression:** im engen Sinn noch nicht angewendet.

## 7h. Projektziel und Ergebnisse vom 28./29.11.2026 (vom Koordinator nachgezählt, wo nicht anders vermerkt)

**Projektziel (Nutzer, 29.11.2026):** Am Ende stehen Trainingsdaten, mit denen man ein Modell feinjustieren oder von Grund auf
trainieren kann. Dafür muss Wichtiges von Unwichtigem getrennt werden, und das sollen die gelernten Gewichte der VI leisten. Das
gehört zum Strang „Rettung der Gewichte“: Der Hinweis-Router wurde auf das falsche Label trainiert (ob die nächste Aktion gelingt)
und soll auf „Hinweis als benutzt gemeldet“ neu trainiert werden, sobald 100 gemischte Aktionen vorliegen. Danach werden die
Gewichte zusätzlich als Auswahl von Trainingsdaten geprüft: gleicher Umfang, Auswahl gegen Zufall, ein kleines Modell von Grund auf
und dann Qwen3-0.6B, gemessen mit nie trainierten Fragen. Vorschlag folgt; nichts läuft ohne Entscheidung des Nutzers.

**Ergebnisse:**
- **Strukturänderungen (kit37):** Alle sechs Änderungen an den Welten verschlechtern das feinjustierte Modell messbar; die
  Kontrolle bleibt bei 40 von 40. Folgeversuch kit38 (folgt das Urteil der eigenen Faktenliste?) ist eingefroren, die Gegenprobe
  bestand mit 10 von 10, der Hauptlauf läuft auf der 3060.
- **Kleines Modell von Grund auf (CT, Teil A2):** Gate verfehlt (13 von 300 gültig, nötig 150). Mit mehr Aufgaben lernt das Modell
  nicht mehr auswendig, aber den Schritt auch nicht: Es nimmt die Form einer Regel, aber aus der falschen Regel. A2 wird ohne
  bewertete Läufe berichtet.
- **Regelpfad gegen Lesen (Z13-2, Test):** Alle vier Hypothesen halten: +26 Punkte für den Regelpfad, 0 falsche von 490,
  Wiederholung 40 von 40. Grenze: Die Fragen sind Schablonen; die Messung mit umformulierten Fragen (35B-Modell) ist freigegeben.
- **Markierungen veralteter Werte (B7):** Richtige Markierungen helfen deutlich; eine falsche Markierung befolgt das Modell in 20
  von 20 Fällen. Ein vorsichtigerer Markierungstext wird gerade gemessen.
- **Zwischenspeicher (B6b):** Eine Wiederholung direkt nach der gleichen Anfrage ist fast eine Kopie; Wiederholungsmessungen
  brauchen deshalb abgeschalteten Zwischenspeicher.
- **Suche (B8, B9):** Nachbarabschnitte helfen bei Fragen mit einer Fundstelle (+0,057 F1); auf LongMemEval schadet eine
  Begrenzung je Gesprächsabschnitt, und ein größerer Kandidatenpool bringt dort nichts.
- **Rerank (Issue #9):** Lange Objekte werden nur nach ihren ersten 2.000 Zeichen beurteilt; ein einzelnes zu langes Paar schaltet
  den Rerank für die ganze Suche ab (sichtbar gemeldet, nicht still).

## 7i. Prüfung durch Codex und Ergebnisse vom 29./30.11.2026 (vom Koordinator nachgezählt, wo nicht anders vermerkt)

**Prüfung wie bei einer Doktorarbeit (Codex als externer Prüfer, mit Prüfpaketen zum Nachrechnen):**

| Kapitel | Runde 3 | danach | heute | was für die nächste Note fehlt |
|---|---|---|---|---|
| VI (Gedächtnis, Gewichte) | nicht bestanden | — | nicht bestanden | der Versuch zur Datenauswahl (Z7f): gelernte Auswahl gegen Zufall, Faustregel und umgekehrte Reihenfolge bei gleicher Datenmenge; ein Nullergebnis genügt |
| Arbeitsteilung Modell / Solver | nicht bestanden | Runden 4 und 5 nicht bestanden | **rite** (Runde 6) | für „cum laude“: wenige scharfe Fragen und eine eingefrorene Auswertung an unabhängig erstellten Aufgaben |
| Feinabstimmung | **rite** | — | rite | für „cum laude“: gesperrter Test kit40 (läuft) und Vergleich „Leser plus clingo“ mit Kosten |

- Codex hat in allen Kapiteln die Zahlen nachgerechnet; durchgefallen sind sie nie an falschen Zahlen, sondern an fehlenden
  Versuchen oder an zu weit gehenden Formulierungen. Beim Kapitel zur Arbeitsteilung wurde Ihre Entscheidung „Mittelweg“
  umgesetzt: sieben Prüfpakete für alles mit erhaltenen Rohdaten, der Rest steht im Kapitel als „extern nicht geprüft, nur Summen“.
- Echte Fehler, die die Prüfung fand und die behoben sind: ein Zähler für „erfundene Gewissheit“, der immer null lieferte (die
  aktuellen Nullwerte stimmen trotzdem, Codex hat unabhängig nachgezählt); eine falsch herum formulierte Aussage zur Regelsuche;
  eine falsch angegebene Toleranz (2 statt 5 Punkte); eine um 7 Sekunden falsche Zeitangabe; Python-Zwischendateien und eine
  unvollständige Prüfsummenliste in den Paketen.

**Ergebnisse:**
- **kit38** (folgt das feinjustierte Modell seiner eigenen Faktenliste?): alle drei Adapter ausgewertet; der dritte Startwert zeigt
  in jedem Arm dieselbe Richtung wie die ersten beiden.
- **kit39** (nennt das Modell einen Autor, auch wenn es keinen abschreiben kann?): die beiden entscheidenden Startwerte widersprechen
  sich. Startwert 35 schreibt ab (13 zu 2, p = 0,007); Startwert 34 nennt immer einen Autor, auch ohne Quelle (40 von 40), der Test
  ist für ihn blind. Startwerte desselben Rezepts unterscheiden sich also stark; deshalb entscheidet der gesperrte Test kit40 über
  fünf Startwerte gemeinsam (Quellen: McCoy u. a. 1911.02969, Dodge u. a. 2002.06305).
- **Agenten-Vergleich Z13-3, Probelauf:** Ein korrigierter Prompt senkte die falsch abgeschriebenen Seiten-IDs von 92 auf 0.

**Ihre Entscheidungen vom 29./30.11.2026** (wörtlich in der VI, `topic:decision`):
- Infrastruktur-Ausfälle werden aus den Trainingsdaten des Routers herausgenommen und getrennt gezählt (Umsetzung durch die
  VI-Code-Session, Release nur mit Ihrer Freigabe).
- Kapitel zur Arbeitsteilung: Mittelweg; lesende Suche auf den GPU-Rechnern; Lehrertexte bereinigt ins private Prüfpaket.
- kit39 ohne Korrektur-Arm; gesperrter Test kit40 vollständig auf dem Partnerrechner, mit dem Vergleich „Leser plus clingo“.
- Z13-3: Seiten-Agent neu mit allen 193 Fragen; Haupttest bis 6.000 Aufrufe.
- Logik-Kern Stufe 2 (Übersetzer von Grund auf): Ressourcen wie beantragt (12 Läufe, etwa 83 Hilfs-Sessions, Ende 06.12.).

**Was läuft (30.11.2026, morgens):**

| Rechner | Aufgabe | Ende (Schätzung) |
|---|---|---|
| CPU-Host | Regel-Induktion, Stufe 3 des Logik-Kerns (5.700 Aufgaben, eingefroren) | etwa 17:00 UTC |
| Karte im Partnerrechner | kit40, Training Startwert 44; danach Logik-Kern Stufe 2 ab 20:00 UTC | 10:00 UTC / Nacht |
| die 3070 | kontrolliertes Training, Startwerte 1 und 2 | heute 21:00, morgen 09:30 UTC |
| 35B-Modell | Agenten-Vergleich Z13-3: SQL-Agent heute, Seiten-Agent morgen, je ab 19:00 UTC | je 22:58 UTC |

**Benannte Abweichungen dieser Tage:** Auf dem CPU-Host liefen am 30.11. von 02:49:57 bis 02:50:58 UTC 9 statt höchstens 8 schwere
Prozesse; die betroffenen 8 Aufgaben werden im Ergebnis gesondert ausgewiesen. Bei der Regel-Induktion liefen 2 Aufgaben nach
einer Zeitüberschreitung ein zweites Mal (~~Ergebnis gleich~~ **Korrektur 01.12.2026:** beide liefen erneut in die
Zeitüberschreitung; die Auswertung mit dem jeweils ersten Datensatz ergab dieselben Zahlen, nur die Laufzeit zweier Jobs
unterscheidet sich um 0,01 s). Der unabhängige Generator-Agent für kit40 hat eine eigene Hilfsdatei
außerhalb seines Verzeichnisses benutzt (keine Information von außen, Fragen bleiben gültig).

## 7j. Ergebnisse, Einsatz und Logik-Kern, 30.11./01.12.2026 (vom Koordinator nachgezählt, wo nicht anders vermerkt)

**Koordination:** Seit 30.11.2026 koordiniert eine neue Koordinations-Session, auf Ihre Entscheidung. Die frühere Koordinations-Session
läuft wieder und beantwortet Rückfragen zur Vorgeschichte.

**Ergebnisse (je mit eigener Nachrechnung):**

| Strang | Ergebnis | Quelle |
|---|---|---|
| Z13-3: Modell liest, Löser schließt, gegen zwei Agenten | **Der Regelweg schlägt beide:** +28,37 Punkte [23,49; 33,26] gegen den SQL-Agenten (139:0), +26,82 [20,80; 33,20] gegen den Seiten-Agenten (129:0). Einschränkung: „richtig“ heißt Übereinstimmung mit einem Parser. | vi-mcp-z13 c8fab8de, score_z13_3.json fd24afd1… |
| Logik-Kern Stufe 3: gelerntes Vorwissen für die Regelsuche | **Hürde verfehlt:** Vorwissen 236 gegen 326 gelöste Aufgaben ohne Vorwissen, −6,3 Punkte [−8,4; −4,3] (Familien-Bootstrap). Erkundung: In allen 120 untersuchten Fällen schloss das Vorwissen einen nötigen Baustein aus, und die Stufengrenze in Prüfschritten ließ die Suche unter 60 s nie weiter. | sr-binder, k4/score.json 44311ae9…, Notiz 3e41363e |
| L1S3: kleines 4,8-Mio.-Modell als Vorwissen | **Kein Nutzen:** 78 von 80 Aufgaben gleich, 2 schlechter, p 0,91. Das frühere negative Ergebnis L1S2 bleibt. | result.json 4efe6206… |
| Kontrollierte Trainingsreihe CT-S2 (Übersetzen nach clingo gegen Denken in Prosa) | **Haupthypothese nicht bestätigt:** Beim festgelegten Startwert 0 umgekehrt (22:106); bei den Startwerten 1 und 2 deutlich in der vorhergesagten Richtung (174:51, 229:29), nur beschreibend. Übertragung auf die Transfer-Testmenge gelingt in allen drei. Startwert 0 lässt bei einer im Training fehlenden Frageform die gefragte Eigenschaft weg (503 von 600), Hypothese. | clingo-think, analysis_seeds012.json 3bbf8ba8… (bytegleich nachgerechnet) |
| Logik-Kern Stufe 2: Übersetzer von Grund auf (5 Mio. Parameter) | **Alle vier Arme unter der Machbarkeitshürde:** bekannte Satzformen bis 93 % exakt (nötig 95 %), neue Formen 3–14 %, natürliche Sprache 0,2 %, frische Namen 0 %. Lesart laut Vorregistrierung: Versagen dieses Parsers mit diesen Daten, nicht des Ansatzes. | analysis_lc2.json c821e733… (bytegleich nachgerechnet) |
| Gedächtnis-Benchmark B10 | Gedächtnis 9,4 Punkte unter vollem Kontext auf LoCoMo [−11,3; −7,6], aber ein 35stel der Eingabe; LongMemEval 53 gegen 54. Mit Zwischenspeicher rechnet der volle Kontext nur 1,05-mal so viel. | vi-bench, b10_scores.json 178ff420… |
| Z7: zwei alte Zahlen | 30-Tage-Rückhalt und erster Z7c-Lauf vom 23.11. sind jetzt aus inhaltsfreien Zeilen reproduzierbar; danach wurde die Datenbankkopie gelöscht (Prüfsumme behalten). | Zeilen c7c378da, Prüfpaket 1bbe930f… |

**Wie wir die Ergebnisse einsetzen können (Vorschläge des Koordinators, keine geprüften Aussagen):**
1. **Strukturfragen an die VI über den Regelweg beantworten** (Z13): Tags und Kanten werden mechanisch zu Fakten, ein Modell
   formuliert nur das Ziel, clingo leitet mit Begründung ab. Das ist der bisher stärkste Beleg für den Logik-Kern und ein
   Kandidat für eine eigene Antwortart in vi-mcp.
2. **Vorwissen nie als Filter, Zeitbudgets in Sekunden** (Stufe 3): Der laufende Folgeversuch prüft, ob Vorwissen als bloße
   Rangfolge hilft. Bis dahin gilt die Regel des Fahrplans: symbolische Suche behalten, auf geprüften Lösungen trainieren.
3. **Keinen eigenen Kleinst-Übersetzer weiterentwickeln** (Stufe 2): Das Übersetzen bleibt bei einem vortrainierten Modell.
   Antwortzeile und Namen sollten mechanisch erzeugt werden, statt das Modell schreiben zu lassen (CT-S2-Beobachtung).
4. **Die VI als Standardweg, voller Kontext nur gezielt** (B10): wo höchste Genauigkeit zählt und der Anfang der Anfrage
   zwischengespeichert werden kann.

**Logik-Kern (Ihr Ziel vom 29.11.: kleiner Übersetzer + clingo + VI-Faktenspeicher + gelernte Relevanz, VI insight:63e0e68e):**

| Baustein | Stand |
|---|---|
| clingo-Kern in vi-mcp (clingo_object, vi_logic, vi_machine) | vorhanden; offen ist die Kennzeichnung unvollständiger Aufzählungen („incomplete“), bei der vi-mcp-Session, die seit 29.11. nicht antwortet |
| VI-Faktenspeicher als Fakten für clingo | funktioniert (Z13: Regelweg schlägt Agenten) |
| Übersetzer Text → Fakten | mit großem vortrainiertem Modell gut (Z13); mit Qwen 0,6B auf 2 von 3 Startwerten gut, aber empfindlich bei neuen Frageformen; von Grund auf mit 5 Mio. Parametern gescheitert |
| gelernte Relevanz (Router, Z7) | nicht belegt: Auswahl-Experiment Z7f fehlt; die Bereinigung der Router-Bewertungen um Infrastruktur-Fehler ist entschieden, aber nicht umgesetzt (kein Commit seit 28.11.), also weder Push noch Deployment möglich |
| Regeln lernen (Induktion in die Bibliothek) | neuronale Lenkung gescheitert; Folgeversuch mit Zeitgrenzen läuft; Z2-Versuch mit großem Lehrermodell freigegeben |
| Fahrplan-Stufen | 1 bestanden, 2 und 3 nicht bestanden, 4–7 nicht begonnen |

Kurz: Der Kern trägt dort, wo die Fakten mechanisch entstehen. Wo ein kleines Modell selbst übersetzen oder die Suche lenken
soll, scheitert er bisher.

**Ihre Entscheidungen vom 30.11./01.12.2026** (wörtlich in der VI):
- CT-S2-Absturz: Nachtrag, dann neu werten (umgesetzt; Neuauswertung fehlerfrei).
- CentralStation: nur die KI-Loganalyse auf das 35B-Modell, eigene Einstellung, gebuchte Fenster sperren.
- Regel-Induktion: Nachlauf zur Ursache ja; Folgeversuch mit Zeitgrenzen in Sekunden ja (erster Probelauf gescheitert, Ursache
  gefunden, Nachtrag, zweiter Probelauf bestanden 20/20); nach dem Scheitern erst Ursache, dann Nachtrag.
- Reranker-Wiederholbarkeitstest: in einem Nachtfenster; die Nacht 30.11./01.12. verstrich durch einen Fehler des Koordinators,
  neu freigegeben für 01./02.12.
- Datenbankkopie vom 23.11.: erst inhaltsfreie Zeilen sichern, dann löschen (gelöscht 01.12. 11:07:52 UTC).
- Z1 läuft weiter (Plan 605d9940 eingefroren); Z2 recherchieren, dann Versuch PREREG_Z2_HY in den nächsten Nächten; Z3 läuft
  weiter (PREREG_Z3F eingefroren); alle Sessions aktualisieren ihre Paper (lokal, geprüft).

**Was läuft (01.12.2026, mittags):**

| Rechner | Aufgabe | Ende (Schätzung) |
|---|---|---|
| CPU-Host | Folgeversuch Regel-Induktion: Aufgabenmenge entsteht, danach Hauptlauf | etwa 21:00–22:00 UTC |
| Partnerkarte (3060) | kit40: Antworten aller fünf Adapter | 02.12. morgens |
| Karte 3070 | Z1 kleine Modelle und 8-Mrd.-Lehrer, danach Z3-F (5 Läufe) | 21:00 UTC / 02.12. |
| CPU am 3070-Rechner | Z2: Vergleichssuche gp2 und binder | etwa 10 Stunden |
| großes Modell (Produktion, nachts) | Reranker-Test, dann Z1-Lehrer bis 05:30 UTC; ab 02.12. Z2 | Nacht |

**Noch offen bei Ihnen:** Hochladen der kit40-Adapter; Z7-Entscheidungen nach dem Zwischenergebnis; die fünf Punkte zur
Rollout-Prüfung (Z14, am dringendsten host-b); Zugangsdaten und Ansible-Anbindung für Z15; die vi-mcp-Session wartet
vermutlich auf eine Freigabe in ihrem Fenster.

## 7k. kit40 ausgewertet: der gesperrte Test des Feinabstimmungs-Rezepts (02.12.2026, vom Koordinator nachgezählt)

**Was geprüft wurde.**
- Das endgültige Rezept (kit35, Qwen3-0,6B) wurde mit fünf Startwerten trainiert und auf 160 neuen Welten getestet.
- Die Welten schrieb ein unabhängiger Agent, der nur eine schriftliche Vorgabe kannte.
- Jede Welt kommt zweimal vor: wörtlich wie im Training und in einer von vier neuen Satzbaufamilien.
- Zwei Wege wurden verglichen:
  - Das Modell urteilt selbst.
  - Das Modell schreibt nur die Fakten auf, und clingo urteilt („Leser plus Löser“).
- Die Entscheidungsregeln waren vorher eingefroren (PREREG_kit40, 30.11.).

**Ergebnis nach den eingefrorenen Regeln:**

| Frage | Ergebnis |
|---|---|
| Liest das Rezept die wörtlichen Sätze sicher (mindestens 136 von 160 richtig)? | **Bei 4 von 5 Startwerten** (139, 158, 159, 159); der fünfte (Startwert 45) schafft nur 119. Urteil: „hängt vom Startwert ab“. |
| Bricht eine neue Satzbaufamilie das Lesen? | Nur die Familie „Zu Aussage sN: …“ (ein Merkzettel je Aussage), und zwar bei 3 von 5 Startwerten. Die anderen drei Familien schaden nicht. |
| Ist Leser plus Löser genauer als das Modell allein? | **Nein, unentschieden**, bei wörtlichen und bei neuen Sätzen. Bei einem Startwert ist das Modell allein auf den neuen Sätzen sogar deutlich besser (140 gegen 128 richtig). |
| Ist Leser plus Löser billiger? | **Ja, bei allen fünf:** etwa ein Viertel der Tokens und der Rechenzeit. clingo selbst braucht unter 2 ms. Speicher spart es nicht. |

**Was das für Sie heißt (Deutung nach dem Ergebnis, entscheidet nichts):**
- **Der frühere Befund gilt so nicht mehr.** Der nachträglich gefundene Befund „Leser plus Löser schlägt das Modell“ (I3′, kit37)
  hält dem vorregistrierten Test nicht stand.
  - Das trainierte Modell ist auf die vom Löser geprüften Urteile trainiert und urteilt deshalb selbst schon fast so gut.
  - Diese Richtung hatte die Literaturrecherche vor den Antworten als Hypothese genannt (RESEARCH_kit40_reader_solver).
- **Was für den Löser bleibt:** Er kostet ein Viertel, und sein Urteil ist nachprüfbar, weil er die Ableitung zeigt.
- **Neu (Hypothese aus den Zählungen):** Bei ungewohnten Sätzen ist die aufgeschriebene Faktenliste nicht der Weg, auf dem das
  Modell zu seinem Urteil kommt.
  - Beispiel: Startwert 43 schreibt nur 98-mal die exakten Fakten auf, urteilt aber 140-mal richtig.
  - Wer die Faktenliste als Begründung des Modells liest, liest also etwas, das sie nicht ist.
- **Startwerte streuen stärker als angenommen:** wörtlich 119 bis 159 von 160. Ergebnisse mit nur einem Startwert sind
  entsprechend unsicher.

**Gültigkeit:**
- Zweimal ausgewertet und vom Koordinator nachgezählt. Alle Zahlen sind gleich; nur die gemessene Laufzeit von clingo weicht in
  der vierten Nachkommastelle ab.
- Der Koordinator fand eine Schwäche des eingefrorenen Auswerteskripts: Ohne installiertes clingo läuft es fehlerfrei durch und
  meldet ein falsches Ergebnis. Für diesen Lauf ist das ausgeschlossen (0 Löserfehler). Für die nächste Version ist vorgemerkt,
  dass das Skript dann abbricht.

**Wo es steht** (lokal, nicht gepusht):
- Ergebnisdokument: RESULTS_kit40 (vi-mcp-sr bbb28d0f).
- Paper: FINETUNING_PAPER §5.38 mit neuem Befund F10; F6 ist als „durch kit40 nicht bestätigt“ markiert (vi-mcp-router
  built-for 84654342, vom Koordinator geprüft).
- Für die Prüfung „cum laude“ im Kapitel Feinabstimmung (Tabelle in 7i) liegt der gesperrte Test damit vor.

**Noch offen bei Ihnen:**
- Pushen der beiden Commits.
- Hochladen der kit40-Adapter.

**Nachtrag 02.12.2026: drei Nachauswertungen der gespeicherten Antworten (erkundend, entscheiden an kit40 nichts).**

Die drei Fragen haben Sie am Vormittag freigegeben. Das Vorgehen:
- Die Auswertungen waren festgelegt, bevor eine Zahl gerechnet wurde (PREREG_kit40_posthoc, 885aa05f).
- Vier Läufe ergaben dasselbe Ergebnis, und der Koordinator hat es nachgezählt.
- Die Gesamtzahlen von kit40 waren beim Festlegen schon bekannt. Deshalb entscheiden die Ergebnisse nur, welche Folgeversuche ich
  vorschlage.

1. **Übereinstimmung der beiden Wege als Warnsignal: taugt nicht.**
   - Wo Modell allein und Lesen + Löser dasselbe sagen, stimmt das Urteil auf den neuen Satzbauformen in 86 bis 99 % der Fälle.
     Die vorab gesetzte Schwelle von 95 % erreicht aber nur ein Startwert von fünf.
   - Lesefehler kann das Signal grundsätzlich nicht sehen: Beide Wege lesen denselben Faktenblock und irren dann gemeinsam. Bei
     Startwert 45 sind 37 seiner 41 Fehler auf wörtlichen Sätzen solche gemeinsamen Irrtümer.
2. **Die Familie „Zu Aussage sN: …; …; …“: teilweise erklärt.**
   - Je mehr Fakten ein Satz trägt, desto mehr fallen weg: 1 % bei einem, 13 % bei zwei, 32 % bei drei Fakten.
   - Zwei Fakten, die mit „, and“ verbunden sind (eine andere Familie), werden fast immer gelesen; dort fehlen nur 1,4 %.
   - Es liegt also nicht nur an der Zahl der Fakten, sondern an dieser Satzform: Kopf mit Thema, dann eine Liste mit Semikolons.
   - Eine zweite Vorhersage (mehr Weglassungen als Erfindungen) scheiterte an zwei, drei ausufernden Antworten, die bis ans
     Tokenlimit liefen. Das steht so im Ergebnis.
3. **Warum Startwert 45 die wörtlichen Sätze schlechter liest: ein einziges Verb.**
   - Alle 97 Fehler stecken in Sätzen mit dem Verb „opposes“ (spricht gegen). s45 liest es jedes Mal als „spricht für“.
   - Andere Formulierungen der Gegenrede („against“, „opposing“) liest s45 fehlerfrei (0 Fehler in 201 Sätzen).
   - „opposes“ kommt in den Trainingsdaten als Faktensatz nicht vor.
   - Dass genau das die Ursache ist, ist eine Hypothese; geprüft ist sie nicht. Am Trainingsverlust war nichts zu sehen.

**Was daraus folgt:**
- Die Vorschläge 5 (Sätze vor dem Lesen mechanisch zerlegen) und 7 (Sätze mit mehreren Fakten ins Training, mit einer
  zurückgehaltenen Satzform zum Testen) zielen jetzt auf diese Familie.
- Eine Regel, nach der man einen Startwert für den Einsatz auswählt (Vorschlag 8), bräuchte Prüfsätze mit *neuen* Verben der
  Ablehnung. Mit den Formulierungen aus dem Training wäre s45 durchgekommen.

**Wo es steht** (lokal, nicht gepusht): RESULTS_kit40_posthoc (vi-mcp-sr 1ad918a8) und FINETUNING_PAPER §5.38 (vi-mcp-router
built-for 5309284f).

## 8. Wo der aktuelle Stand steht

- Zieltabelle: [GOALS.md](GOALS.md)
- GPU-Plan: VI-Eintrag `schedule:gpu`
- Status je Strang: VI-Einträge `status:<strang>` (z. B. `status:z3`, `status:z11-virtual-llm`)
- Tagesordnung des Abschlusstags: VI-Eintrag `agenda:2511-consolidation`
