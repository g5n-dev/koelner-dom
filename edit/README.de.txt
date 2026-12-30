KÖLNER DOM    /    Videoschnitt in Blender 5.2 LTS
──────────────────────────────────────────────────
Wählen Sie oben rechts die Szene. 01 enthält die Baugeschichte, 02 den
Modellaufbau. Bei einem Einzelprojekt ist nur der gewählte Film vorhanden.
Die Bildnummern entsprechen den Szenen 08 und 09 der Architekturprojekte.
Bild 1 liegt bei 00:00:00. Auflösung 2560 × 1440 bei 24 Bildern pro Sekunde.

Die beiden fertigen MP4-Dateien mit chinesischen Namen und der Ordner
剪辑素材 müssen neben Koelner_Dom_Edit.blend liegen. Behalten Sie die Namen
und die relativen Pfade bei.

Kanäle
    1   Ton des jeweiligen fertigen Films. Fehlt der Film, bleibt die Spur stumm.
    2   Bild ohne Beschriftung. Für jede Einstellung ein eigener Ausschnitt.
    3   Ursprüngliche chinesische Titelgrafik, nach Einstellungen geteilt.
    4   Bearbeitbarer chinesischer Text.
    5   Bearbeitbarer englischer Text.
    6   Bearbeitbarer deutscher Text.
    7   Auf- und Abblende.

Zeigen Sie mit den Schaltern neben den Namen jeweils nur einen der Kanäle
3 bis 6 an. Für eine Fassung ohne Schrift blenden Sie alle vier aus. Wählen
Sie einen Textstreifen und drücken Sie N, um Inhalt und Gestaltung zu ändern.
Verschieben Sie beim Umschnitt immer Bild, Titelgrafik und alle Textstreifen
der jeweiligen Einstellung gemeinsam. Prüfen Sie danach die Anschlüsse,
die Musik und die Markierungen in der Zeitleiste. Für neue Titel im
ursprünglichen Satz können Sie film/artwork/titles.py verwenden.

Die Ausgabe der aktiven Szene landet im Ordner Exports neben dem Projekt.
Erneute Kodierung, Blenden und Farbmanagement können zu kleinen Abweichungen
von der veröffentlichten Fassung führen. Für Änderungen an Kamera, Geometrie
oder Beleuchtung verwenden Sie das Architekturprojekt und film/render.py.
