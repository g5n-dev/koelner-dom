"""Localized names for the object's short K numbers. Blender retains Chinese labels."""
PARTS=[
 ('Base and half-metre scale','Sockel mit Halbmeterskala'),('Wall, arch and corbels','Mauer, Bogen und Konsolen'),
 ('Deck and two timber pads','Bühne mit Kanthölzern'),('Front cross-braces','Vorderes Kreuz'),
 ('Side braces by the deck','Streben an der Bühne'),('Rear cross-braces','Hinteres Kreuz'),
 ('Outer cross-braces','Seitliches Kreuz'),('Beams and bearings','Balken und Lager'),
 ('Pivot socket','Gelenkpfanne'),('Mast and iron shoe','Kaiserstiel und Schuh'),
 ('Front slates','Schiefer vorn'),('Right slates','Schiefer rechts'),
 ('Rear slates','Schiefer hinten'),('Left slates','Schiefer links'),('Octagonal hood','Achteckige Haube'),
 ('Boom and stays','Ausleger und Streben'),('Axle and main drum','Welle und Trommel'),
 ('Near treadwheel','Vorderes Tretrad'),('Far treadwheel','Hinteres Tretrad'),
 ('Drum coil','Wicklung'),('Sheave near the mast','Rolle am Mast'),('Sheave at the tip','Rolle an der Spitze'),
 ('Fixed rope arcs','Feste Seilbögen'),('Rope along the boom','Seil am Ausleger'),
 ('From axle to sheave','Welle bis Rolle'),('From tip to eye','Ausleger bis Ring'),
 *[(f'Changing arc {j}',f'Veränderlicher Bogen {j}')for j in range(1,5)],
 *[(f'Rope marker {i}.{j}',f'Seilmarke {i}.{j}')for j in range(1,4)for i in range(1,4)],
 ('Block with mason’s mark','Stein mit Steinmetzzeichen'),('Tongs and pin','Zange mit Bolzen'),
 ('Hauling support','Stütze der Winde'),('Guide sheave','Leitrolle'),('Crank and small drum','Kurbel und Trommel'),
 ('Vertical hauling line','Senkrechtes Zugseil'),
 *[(f'Guide arc {j}',f'Seilbogen {j}')for j in range(1,6)],
 *[(f'Hauling line {j}',f'Zugseil {j}')for j in range(1,13)]]
for i,human in enumerate([('Front wheel','Vorn'),('Far wheel','Hinten'),('Windlass','Winde')]):
    for j,(a,b)in enumerate([('tunic','Rock'),('head','Kopf'),('right boot','Stiefel rechts'),('right thigh','Schenkel rechts'),
            ('right shin','Schienbein rechts'),('right arm','Oberarm rechts'),('right forearm','Unterarm rechts'),
            ('right hand','Hand rechts'),('left boot','Stiefel links'),('left thigh','Schenkel links'),
            ('left shin','Schienbein links'),('left arm','Oberarm links'),('left forearm','Unterarm links'),('left hand','Hand links')]):
        if i==2 and j==13:a,b='hand on crank','Kurbelhand'
        PARTS.append((human[0]+' · '+a,human[1]+' · '+b))
MATS=[
    ('Oak','Eiche'),('Fresh oak','Frische Eiche'),('Aged oak','Alte Eiche'),('Sapwood','Splint'),
    ('End grain','Stirnholz'),('Pegs','Zapfen'),('Split','Riss'),('Tar','Teer'),
    ('Blue-grey slate','Blaugrauer Schiefer'),('Wet slate','Nasser Schiefer'),('Blue slate','Blauer Schiefer'),
    ('Lead','Blei'),('Wrought iron','Schmiedeeisen'),('Bright iron','Blankes Eisen'),('Brass','Messing'),('Gold leaf','Blattgold'),
    ('Hemp','Hanf'),('Dark hemp','Dunkler Hanf'),('Hauling line','Zugseil'),('Red marker','Rote Marke'),
    ('Chalk','Kreide'),('Groove','Rille'),('Pale trachyte','Heller Trachyt'),('Old trachyte','Alter Trachyt'),
    ('Infill','Füllstein'),('Joint','Fuge'),('New stone','Neuer Stein'),('Tool marks','Werkspuren'),
    ('Linen','Leinen'),('Blue wool','Blaue Wolle'),('Blue folds','Blaue Falten'),('Madder wool','Krappwolle'),('Red folds','Rote Falten'),
    ('Green wool','Grüne Wolle'),('Green folds','Grüne Falten'),('Wool','Wolle'),('Leather','Leder'),('Boot','Stiefel'),
    ('Skin','Haut'),('Cheeks','Wangen'),('Lips','Lippen'),('Chestnut hair','Braunes Haar'),('Grey hair','Graues Haar'),
    ('Eye','Auge'),('Brow','Braue'),('Bore','Öffnung'),('Base','Sockel'),('Base trim','Rand')]
assert (len(PARTS),len(MATS))==(104,48)
