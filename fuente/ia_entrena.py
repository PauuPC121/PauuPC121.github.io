# Entrena la red que entiende lo que se le pide a la Barcelona de la ventana. Es pequeña (unos 100 KB) y se ejecuta en el navegador: lo que se escribe no sale de ahí.
# Uso (necesita PyTorch, en CPU tarda un minuto):  python ia_entrena.py ../capas/ia.bin
# Frase → trozos de palabra y palabras sueltas → 4096 casillas → vectores de 24 → 48 neuronas → una probabilidad por cosa. La parte que la usa es ia.js: si se cambia «trozos», hay que cambiarlo en los dos sitios.
import json
import random
import re
import struct
import sys
import unicodedata

import numpy as np
import torch

random.seed(7), np.random.seed(7), torch.manual_seed(7), torch.set_num_threads(4)
SAL = ["sol", "nubes", "cubierto", "lluvia", "tormenta", "niebla", "nieve", "agua", "selva", "gaudi", "futuro", "ovni", "globos", "cuadro", "bloques", "arena", "flor", "otono", "arcoiris",
       "real", "sorpresa", "quita", "suma", "poco", "mucho", "noche"]
CAS, DIM, OCU = 4096, 24, 48

# cómo lo diría la gente: castellano | catalán | inglés
F = {
    "sol": "sol, que salga el sol, un día soleado, cielo azul, despejado, cielo despejado, buen tiempo, verano, un día de verano, sin una nube, día de playa, hace calor, mucho sol, que haga sol, solazo, cielo limpio, que deje de llover, que escampe, quita las nubes, un dia radiante, tiempo de playa, soleado y claro | que surti el sol, dia assolellat, cel blau, cel clar, bon temps, estiu, un dia d'estiu, fa sol, sense núvols, que pari de ploure, serè, cel serè, dia de platja, que faci sol | sun, sunny, clear sky, blue sky, a sunny day, summer, nice weather, good weather, sunshine, beach day, no clouds, stop the rain, make it sunny, clear weather, bright day",
    "nubes": "nubes, algunas nubes, nubes y claros, unas nubecitas, nubes blancas, nubes de algodón, parcialmente nublado, con nubes, cielo con nubes, pon nubes, nubes bonitas, cuatro nubes, nubes sueltas, cielo de nubes, nubarrones blancos, un cielo bonito con nubes | núvols, alguns núvols, núvols i clarianes, amb núvols, núvols blancs, posa núvols, cel amb núvols, núvols solts, un cel bonic amb núvols | clouds, some clouds, partly cloudy, white clouds, fluffy clouds, add clouds, a few clouds, scattered clouds, puffy clouds, nice sky with clouds, clouds passing by",
    "cubierto": "mal tiempo, hace mal tiempo, tiempo feo, nublado, cielo gris, cubierto, encapotado, un día gris, todo nublado, muy nublado, un día triste, como en londres, cielo tapado, plomizo, día feo, totalmente cubierto | mal temps, ennuvolat, cel gris, tapat, un dia gris, molt ennuvolat, cel tapat, com a londres, dia trist | bad weather, overcast, grey sky, gray sky, cloudy, gloomy, a gray day, dull day, like london, dark clouds, cloudy day",
    "lluvia": "lluvia, que llueva, llueve, lloviendo, que caiga agua, un chaparrón, lluvia fina, llovizna, chubascos, día lluvioso, gotas en el cristal, que se moje todo, que esté lloviendo, un día de lluvia, aguacero, ponme lluvia, chirimiri, que diluvie un poco, lloviendo a cántaros, paraguas, que se ponga a llover, mojada, que llueva a mares, gotas | pluja, que plogui, plou, ploure, un xàfec, plugim, dia plujós, està plovent, que caigui aigua, un ruixat, posa pluja, plou a bots i barrals, paraigua, que es posi a ploure, mullada, gotes | rain, make it rain, raining, rainy, drizzle, showers, a rainy day, raindrops, pouring, heavy rain, light rain, raining cats and dogs, umbrella, wet, start raining, drops",
    "tormenta": "tormenta, rayos, truenos, relámpagos, tempestad, tormenta eléctrica, que caigan rayos, un temporal, rayos y truenos, tormentón, que truene, huracán, tifón, un rayo, tormenta de verano, tormenta perfecta | tempesta, llamps, trons, llampecs, tempesta elèctrica, llamps i trons, un temporal, que caiguin llamps, huracà | storm, thunder, lightning, thunderstorm, electric storm, lightning bolts, tempest, hurricane, stormy, thunder and lightning",
    "niebla": "niebla, bruma, neblina, que no se vea nada, mucha niebla, niebla espesa, como silent hill, niebla misteriosa, ciudad entre la niebla, calina, humo, día de niebla, envuelta en niebla | boira, boirina, molta boira, boira espessa, ciutat entre la boira, dia de boira, broma | fog, foggy, mist, misty, haze, thick fog, dense fog, like silent hill, smoke, a foggy day",
    "nieve": "nieve, que nieve, nevando, nevada, nevar, una nevada, todo blanco, navidad blanca, invierno, copos de nieve, que caiga nieve, ciudad nevada, muchísima nieve, polo norte, siberia, frío polar, nieve en los tejados, cubierta de nieve, tejados blancos, era de hielo, glaciación, ventisca, como en los alpes, paisaje navideño, navidad, tejados nevados, frío, mucho frío, que haga frío, nevazo, muñecos de nieve, esquiar, alaska, groenlandia, papá noel, reyes magos | neu, que nevi, nevant, nevada, nevar, tot blanc, nadal blanc, hivern, flocs de neu, ciutat nevada, coberta de neu, pol nord, nadal, teulades blanques, fred, molt de fred, ninots de neu, esquiar, alaska, groenlàndia | snow, make it snow, snowing, snowy, blizzard, winter, white christmas, snowflakes, covered in snow, north pole, ice age, snowy roofs, christmas, snowfall, cold, freezing, very cold, snowman, skiing, alaska, greenland, santa claus",
    "agua": "acuática, ciudad acuática, inunda las calles, el agua hasta los balcones, si se derrite el hielo de los polos, se derriten los glaciares, inunda la ciudad, inundación, inundada, que suba el mar, sube el nivel del mar, bajo el agua, sumergida, como venecia, venecia, atlántida, la atlántida, tsunami, un tsunami, maremoto, diluvio universal, el mar se come la ciudad, canales en las calles, calles llenas de agua, que se derritan los polos, deshielo, waterworld, ahoga la ciudad, hunde la ciudad, ciudad hundida, mete el mar en la ciudad, que el mar llegue hasta aquí, cambio climático, llena la ciudad de agua, inúndala, inúndalo todo, inundar barcelona, que el agua cubra las calles, olas gigantes, sube el agua, mar por todas partes, ciudad flotante, sube la marea, marea alta, barcelona sumergida, inundaciones, ahógala, una ola enorme, olas, una ola gigante, que se derrita el hielo, si se derriten los polos, el agua hasta las azoteas, calles inundadas, rodeada de agua, con el agua al cuello, océano, en medio del océano, un lago, agua, agua por las calles, góndolas, que rebose el mar, riada, desbordamiento, la ciudad bajo el mar, submarina, arca de noé | inunda els carrers, inunda barcelona, aquàtica, inunda la ciutat, inundació, inundada, que pugi el mar, puja el nivell del mar, sota l'aigua, submergida, com venècia, l'atlàntida, tsunami, sisme submarí, canals als carrers, omple-ho d'aigua, carrers plens d'aigua, enfonsa la ciutat, desgel, que el mar arribi fins aquí, inunda-ho tot, onades gegants, puja la marea, inundar barcelona, una onada enorme, onades, si es desfan els pols, envoltada d'aigua, oceà, un llac, aigua, aigua pels carrers, gòndoles, la ciutat sota el mar, submarina, riuada | underwater city, under water, aquatic, flood the city, flood, flooded, raise the sea, sea level rise, rising sea, underwater, sunken city, like venice, venice, atlantis, tsunami, tidal wave, canals in the streets, waterworld, drown the city, submerge it, water everywhere, melt the ice caps, giant waves, high tide, fill the streets with water, climate change, a huge wave, waves, water, water in the streets, if the poles melted, surrounded by water, ocean, in the middle of the ocean, a lake, gondolas, city under the sea, submarine, the sea swallows the city",
    "selva": "plantas que trepan por los edificios, que trepen las plantas, enredaderas en las fachadas, selva, jungla, que la naturaleza se la coma, cubierta de plantas, llena de vegetación, abandonada, ciudad abandonada, como the last of us, post apocalíptica, apocalipsis, apocalipsis zombi, zombis, enredaderas, hiedra por las fachadas, bosque, un bosque, todo verde, ciudad verde, amazonas, amazonia, naturaleza salvaje, sin humanos, después de los humanos, soy leyenda, plantas por todas partes, llena de árboles, musgo, que crezcan plantas, jumanji, hazla más verde, jardines verticales, tomada por la naturaleza, dentro de mil años sin nadie, chernóbil, ciudad jardín, reverdécela, ecológica, si no quedara nadie, sin gente, sin personas, desierta de gente, cuando ya no estemos, plantas, árboles, muchos árboles, hojas verdes, tropical, vegetación, naturaleza, raíces y lianas, lianas, comida por las plantas, parque natural, invernadero, edificios cubiertos de plantas, se la traga la selva, verde, más verde | selva, jungla, que la natura se la mengi, coberta de plantes, plena de vegetació, abandonada, apocalipsi, zombis, heura a les façanes, un bosc, tot verd, ciutat verda, amazones, natura salvatge, sense humans, plena d'arbres, que creixin plantes, molsa, coberta d'heura, sense gent, si no hi quedés ningú, plantes, arbres, molts arbres, tropical, vegetació, natura, lianes, edificis coberts de plantes, verd, més verd | jungle, overgrown, covered in plants, nature takes over, abandoned city, like the last of us, post apocalyptic, apocalypse, zombies, zombie apocalypse, ivy on the buildings, forest, turn it into a forest, all green, green city, amazon rainforest, without humans, i am legend, vines everywhere, full of trees, moss, jumanji, wild nature, make it greener, without people, no one left, if nobody was left, plants, trees, lots of trees, tropical, vegetation, nature, lianas, buildings covered in plants, swallowed by the jungle, greenery, greener",
    "gaudi": "cerámica rota, fachadas de cerámica, trozos de cerámica, gaudí, estilo gaudí, que la haga gaudí, si gaudí hubiera hecho toda la ciudad, trencadís, mosaico, mosaicos, park güell, como el park güell, modernista, modernismo, casa batlló, cerámica, azulejos, llena de azulejos, cerámica de colores, casas de colores, colorida, con muchos colores, píntala de colores, edificios de colores, más alegre, que la reconstruya gaudí, toda como la sagrada familia, la pedrera, vidriera, multicolor, azulejos rotos, barcelona de colores | gaudí, estil gaudí, que la faci gaudí, trencadís, mosaic, park güell, com el park güell, modernista, modernisme, casa batlló, ceràmica, rajoles, plena de rajoles, cases de colors, colorida, amb molts colors, que la reconstrueixi gaudí, edificis de colors, la pedrera | gaudi, gaudi style, rebuilt by gaudi, if gaudi had built it all, mosaic, mosaics, tiles, park guell, modernist, art nouveau, casa batllo, ceramic, ceramic tiles, colourful, colorful buildings, broken tiles, paint it in colours, coloured houses, stained glass, more cheerful",
    "futuro": "futuro, futurista, en el futuro, el año 2100, en 2100, en 2077, cyberpunk, dentro de cien años, dentro de 500 años, coches voladores, rascacielos, ciudad del futuro, ciencia ficción, blade runner, neones, tecnológica, hologramas, torres gigantes, como dubai, como tokio, como nueva york, manhattan, smart city, robots, naves por las calles, drones, ultramoderna, moderna, siglo 22, siglo xxii, el quinto elemento, que vuelen los coches, edificios altísimos, megaciudad, viaja al futuro, barcelona 2100, llévala al futuro, high tech, hazla más moderna, revoluciona la ciudad, silicon valley, en el año 2050, el año 2200, en el 2150, año 3000, en 2300, dentro de mil años, dentro de unos siglos, de aquí a cien años, cómo será en el futuro, avanzada, tecnología punta, edificios de cristal, torres de cristal, luces de neón, ciudad inteligente, coches que vuelan, metrópolis, star trek, los supersónicos | futur, futurista, en el futur, l'any 2100, d'aquí a cent anys, cotxes voladors, gratacels, ciutat del futur, ciència ficció, neons, tecnològica, hologrames, torres gegants, com dubai, com tòquio, com nova york, moderna, viatja al futur, porta-la al futur, l'any 2050, l'any 2200, el 2150, any 3000, d'aquí a mil anys, d'aquí uns segles, com serà en el futur, llums de neó, edificis de vidre, cotxes que volen, metròpolis | future, futuristic, in the future, year 2100, 2077, cyberpunk, in a hundred years, flying cars, skyscrapers, city of the future, sci-fi, science fiction, blade runner, neon, high tech, holograms, giant towers, like dubai, like tokyo, like new york, manhattan, modern city, smart city, take it to the future, drones, megacity, in 2050, the year 2200, in 2150, year 3000, a thousand years from now, centuries from now, how will it look in the future, glass towers, neon lights, cars that fly, metropolis, star trek, the jetsons, advanced technology",
    "ovni": "ovnis, un ovni, extraterrestres, aliens, invasión alienígena, invasión extraterrestre, marcianos, que vengan los marcianos, platillo volante, platillos volantes, nave espacial, una nave nodriza, independence day, la guerra de los mundos, alienígenas, que nos invadan, abducción, encuentros en la tercera fase, nave gigante, star wars, naves espaciales, que aterricen los aliens, una nave encima de la sagrada familia, visitantes del espacio, invasores, nos atacan, área 51, et, v los visitantes | ovnis, un ovni, extraterrestres, aliens, invasió alienígena, marcians, plat volador, nau espacial, nau mare, la guerra dels mons, que ens envaeixin, abducció, una nau gegant, naus espacials | ufo, ufos, aliens, alien invasion, an alien ship, flying saucer, spaceship, mothership, independence day, war of the worlds, martians, invaders, abduction, giant ship, star wars, we are under attack, spaceships, area 51",
    "globos": "globos, globos aerostáticos, muchos globos, globos en el cielo, como capadocia, capadocia, globos de colores, llena el cielo de globos, festival de globos, un globo, globos volando, viaje en globo, phileas fogg, globos gigantes, un viaje en globo, el cielo lleno de globos, globos de aire caliente | globus, globus aerostàtics, molts globus, globus al cel, com la capadòcia, globus de colors, omple el cel de globus, festival de globus, un globus, el cel ple de globus | balloons, hot air balloons, balloon festival, like cappadocia, cappadocia, fill the sky with balloons, a balloon, colorful balloons, balloons in the sky, balloon ride",
    "cuadro": "van gogh, un cuadro, como un cuadro, estilo van gogh, la noche estrellada, pintura, píntala al óleo, óleo, acuarela, impresionista, impresionismo, monet, pinceladas, una pintura, hazla arte, obra de arte, como pintada a mano, lienzo, pintada, estilo pictórico, cuadro impresionista, artística, conviértela en un cuadro, un picasso, picasso, dibujada, un dibujo, dalí, joan miró, ilustración, en un museo, impresionismo, pintada por un artista, como si la pintara un niño, de pincel, trazos de pintura, girasoles | van gogh, un quadre, com un quadre, pintura, pinta-la a l'oli, oli, aquarel·la, impressionista, monet, pinzellades, una obra d'art, pintada a mà, converteix-la en un quadre, picasso, un dibuix, artística, dalí, impressionisme, pintada per un artista, traços de pintura | van gogh, a painting, like a painting, starry night, oil painting, watercolor, watercolour, impressionist, monet, brush strokes, make it art, work of art, hand painted, canvas, turn it into a painting, picasso, a drawing, artistic, sketch, illustration, impressionism, painted by an artist, paint strokes, sunflowers",
    "bloques": "minecraft, como minecraft, bloques, hecha de bloques, cubos, de cubos, píxeles, pixelada, pixel art, 8 bits, ocho bits, lego, de lego, como un videojuego, videojuego, estilo retro de videojuego, vóxeles, voxel, cuadraditos, como en roblox, roblox, nintendo, construida con legos, de juguete, videojuego antiguo, gameboy, mundo de cubos, arcade, piezas de construcción, cubitos, con cubitos, hecha con cubos, de piezas, piezas de juguete, de cuadrados, cuadrada, a cuadros, mundo cuadrado, con bloques de construcción, en baja resolución, retro | minecraft, com el minecraft, blocs, feta de blocs, cubs, píxels, pixelada, pixel art, 8 bits, vuit bits, lego, com un videojoc, videojoc, quadradets, de joguina, món de cubs, roblox, cubets, amb cubets, feta de peces, de quadrats, en baixa resolució | minecraft, like minecraft, blocks, made of blocks, cubes, pixels, pixelated, pixel art, 8 bit, 8-bit, lego, made of lego, like a video game, videogame, voxels, voxel, roblox, nintendo, toy city, retro game, arcade, little cubes, with cubes, building blocks, toy bricks, bricks, squares, low resolution, low poly",
    "arena": "desierto, un desierto, dunas, arena, llena de arena, tormenta de arena, marte, en marte, planeta rojo, dune, arrakis, sáhara, como el sáhara, mad max, enterrada en arena, sequía, calima, polvo del sáhara, egipto, planeta marte, llévala a marte, sepultada por la arena, dunas gigantes, tierra seca, ciudad en el desierto, arabia, lawrence de arabia, polvo, tatooine | desert, un desert, dunes, sorra, plena de sorra, tempesta de sorra, mart, a mart, planeta vermell, dune, sàhara, enterrada en sorra, sequera, calitja, porta-la a mart, egipte | desert, turn it into a desert, dunes, sand, sandstorm, covered in sand, mars, on mars, red planet, dune, arrakis, sahara, mad max, buried in sand, drought, dust storm, egypt, take it to mars, tatooine",
    "flor": "primavera, cerezos en flor, cerezos, sakura, flores, almendros en flor, árboles rosas, árboles en flor, como en japón, japón en primavera, kioto, pétalos, que florezca, florecida, llena de flores, rosa, todo rosa, romántica, flores rosas, hanami, cerezos japoneses, que caigan pétalos, árboles floridos, haz que florezca | primavera, cirerers en flor, cirerers, flors, ametllers florits, arbres roses, arbres florits, com al japó, pètals, que floreixi, plena de flors, rosa, romàntica, kyoto | spring, cherry blossoms, cherry trees, sakura, flowers, pink trees, blossom, like japan, japan in spring, petals, make it bloom, full of flowers, pink, romantic, kyoto, blooming trees",
    "otono": "otoño, en otoño, hojas secas, hojas cayendo, que caigan las hojas, árboles naranjas, árboles rojos, octubre, noviembre, colores de otoño, hojas marrones, hojarasca, central park en otoño, otoñal, castañada, hojas de colores, árboles amarillos, halloween | tardor, a la tardor, fulles seques, fulles caient, que caiguin les fulles, arbres taronges, arbres vermells, octubre, novembre, colors de tardor, castanyada, tardorenca, arbres grocs | autumn, fall colors, fall foliage, dry leaves, falling leaves, orange trees, red trees, october, november, autumn leaves, golden leaves, halloween, yellow trees, like central park in the fall",
    "arcoiris": "arcoíris, un arcoíris, arco iris, un arco iris, doble arcoíris, arcoíris gigante, arco de colores, un arcoiris encima de la sagrada familia, unicornios, orgullo, bandera del orgullo, pride, arcoiris en el cielo | arc de sant martí, un arc de sant martí, arc iris, arc de colors, doble arc de sant martí, unicorns, orgull | rainbow, a rainbow, double rainbow, giant rainbow, unicorns, pride, rainbow in the sky, over the rainbow",
    "real": "vuelve a la normalidad, la barcelona real, como estaba, déjala como estaba, normal, la de verdad, volver, restaurar, deshacer, quítalo todo, borra todo, sin efectos, el tiempo real, en directo, reset, reinicia, vuelve a la real, quita todo, déjalo como antes, original, la barcelona de siempre, el tiempo que hace ahora, vuelve a la realidad, cancela, para, stop, arréglala | torna a la normalitat, la barcelona real, com estava, deixa-la com estava, normal, la de veritat, tornar, desfer, treu-ho tot, sense efectes, el temps real, en directe, original, treu tot, atura, el temps que fa ara, torna a la realitat | back to normal, the real barcelona, as it was, normal, reset, undo, restore, remove everything, no effects, real weather, live weather, original, clear all, go back, real life, put it back, stop, cancel",
    "sorpresa": "sorpréndeme, sorpresa, lo que quieras, elige tú, algo loco, haz algo loco, algo al azar, aleatorio, inventa algo, improvisa, invéntate algo, dame algo chulo, haz lo que quieras, algo diferente, algo espectacular, una locura, lo que te dé la gana, flipa, déjame flipando, algo único, revoluciona, lo que te apetezca, haz lo que te apetezca, como tú veas, tú decides, elige, decide tú, usa tu imaginación, impresióname, a tu gusto, algo raro, algo original | sorprèn-me, sorpresa, el que vulguis, tria tu, alguna cosa boja, a l'atzar, aleatori, inventa't alguna cosa, improvisa, fes el que vulguis, una bogeria, el que et vingui de gust, tu decideixes, tria, impressiona'm, alguna cosa rara | surprise me, surprise, whatever you want, you choose, something crazy, random, make something up, improvise, do something cool, anything, something different, blow my mind, up to you, you decide, your choice, impress me, use your imagination, something weird, i feel lucky",
    "noche": "de noche, que sea de noche, noche, por la noche, luna, luna llena, estrellas, anochecer, atardecer, puesta de sol, que se haga de noche, oscuridad, amanecer, a medianoche, noche cerrada, con las luces encendidas, sunset | de nit, que sigui de nit, nit, lluna, lluna plena, estrelles, capvespre, posta de sol, alba, foscor, que es faci de nit | night, at night, make it night, moon, full moon, stars, sunset, dusk, dawn, sunrise, darkness, midnight, night time",
}
POCO = "un poco de, un poco, un poquito de, algo de, ligera, suave, un pelín de, una pizca de | una mica de, una mica, un xic de, lleugera, suau | a bit of, a little, a little bit of, slightly, light, just a touch of".split("|")
MUCHO = "mucha, mucho, muchísima, muchísimo, un montón de, a tope de, a lo bestia, brutal, exagerada, máxima, súper, una barbaridad de, extrema, enorme | molta, molt, moltíssima, un munt de, a tope de, bestial, exagerada, extrema, enorme | a lot of, lots of, tons of, massive, extreme, huge, crazy, insane, loads of".split("|")
PRE = "que venga, que vengan, que aparezca, que aparezcan, que se vea, que parezca, haz que parezca, que lleguen, que caiga, que salga, quiero, quiero que haya, quiero ver, pon, ponme, ponle, haz, hazme, haz que haya, me gustaría, me gustaría ver, puedes poner, podrías poner, a ver, y si hubiera, y si fuera, imagina, que haya, que sea, conviértela en, convierte barcelona en, convierte la ciudad en, transforma la ciudad en, transfórmala en, barcelona, barcelona con, barcelona en, la ciudad con, cambia a, cambia el tiempo a, enséñame, dame, crea, genera, una barcelona, una ciudad, una ciudad con, me apetece, estaría guay, mola, venga, oye pon, por favor pon, hoy quiero, en plan, tipo, algo tipo, como si fuera, hazla, hazla tipo, ponla | que vingui, que vinguin, que aparegui, que sembli, que arribin, que caigui, vull, vull que hi hagi, vull veure, posa, posa'm, fes, fes que hi hagi, m'agradaria, pots posar, a veure, i si hi hagués, imagina, que hi hagi, que sigui, converteix-la en, converteix barcelona en, transforma la ciutat en, barcelona, barcelona amb, canvia a, canvia el temps a, ensenya'm, crea, una barcelona, si us plau, tipus, com si fos, fes-la | make it look like, i want, i want to see, i'd like, make it, make, give me, show me, put, add some, can you make, could you do, please, what if there was, what if it was, imagine, turn it into, turn barcelona into, turn the city into, transform it into, barcelona, barcelona with, barcelona in, city with, change to, change the weather to, create, generate, let's have, something like, like, as if it was, let there be".split("|")
POS = "en barcelona, en la ciudad, ahora, por favor, porfa, ya, sobre la ciudad, encima de la sagrada família, en la sagrada familia, por la ventana, por todas partes, hoy, a la vez, en toda la ciudad, para siempre, tío, gracias, desde la oficina | a barcelona, a la ciutat, ara, si us plau, sobre la ciutat, a la sagrada família, per la finestra, per tot arreu, avui, gràcies | in barcelona, in the city, now, please, over the city, on the sagrada familia, everywhere, today, thanks, outside the window, right now".split("|")
Y = ["y", "y también", "con", "y además", ",", "más"], ["i", "i també", "amb", "i a més", ","], ["and", "and also", "with", "plus", ","]
SUMA = "además, también, añade, y ahora también, encima, súmale, agrega, y además pon, añádele, sin quitar lo anterior, a la vez | a més, també, afegeix, i ara també, a sobre, suma-hi, afegeix-hi | also, add, in addition, on top of that, now also, as well, plus, keep that and add".split("|")
QUITA = "quita, quítame, sin, fuera, elimina, borra, no quiero, que no haya, que desaparezca, que desaparezcan, saca, ya no quiero, que pare, basta de, no más | treu, sense, fora, elimina, esborra, no vull, que no hi hagi, que desaparegui, prou de, no més | remove, no, without, delete, i don't want, take away, get rid of, no more, stop, clear the".split("|")
ART = [["el", "la", "los", "las", "", "el", "la"], ["el", "la", "els", "les", ""], ["the", "the", ""]]
OTRAS = "una vaca, una vaca en la luna, un elefante, qué comes, cuál es tu comida favorita, tu color favorito, cómo estás, qué haces, instagram, tienes instagram, whatsapp, el tiempo pasa volando, barcelona, la ciudad, edificios, una ventana, el real madrid, real madrid, un café, quiero un café, programar en java, sabes programar, programas en python, java, python, javascript, desarrollador, quién te ha hecho, quién te ha programado, cuánto cuesta una web, presupuesto, enséñame los proyectos, tus proyectos, llámame, escríbeme, qué tiempo hará mañana, un unicornio volador en moto, comida, tengo hambre, una hamburguesa, hazme la compra, política, el presidente, novia, amor, fuego en la ciudad, una explosión, bomba, hola, buenas, qué tal, cómo te llamas, quién eres, qué puedes hacer, ayuda, cuánto cobras, contrátame, quiero contratarte, qué hora es, gracias, adiós, me gusta tu web, eres una ia, cuéntame un chiste, quién es pau, dónde estás, qué es esto, asdf, asdfgh, jajaja, vale, sí, no sé, test, prueba, probando, 1234, tienes experiencia con react, cuál es tu correo, un dragón, pon un dragón, godzilla, un dinosaurio, un gato gigante, messi, el barça, fútbol, pizza, un perro, madrid, la torre eiffel, terremoto, fuego, un incendio, volcán, un volcán, king kong, castellers, fuegos artificiales, tibidabo, haz los deberes, escribe un poema, cuánto es dos más dos, abre la ventana, enciende la luz, apaga el ordenador, música, pon música, coche, casa, trabajo, precio, descargar currículum | com estàs, què fas, com va tot, barcelona, la ciutat, qui t'ha programat, quant costa una web, un cafè, saps programar, java, python, els teus projectes, tinc gana, hola, bon dia, com et dius, qui ets, què pots fer, ajuda, quina hora és, gràcies, adéu, m'agrada la teva web, un drac, posa un drac, un gat gegant, el barça, foc, un volcà, terratrèmol, castellers, focs artificials, prova, no ho sé, música, qui és en pau | what is your favourite food, your favorite color, what do you like, do you speak spanish, the city, barcelona, who made you, how much is a website, a coffee, can you code, java, python, javascript, developer, your projects, show me your projects, call me, i am hungry, a burger, politics, love, an explosion, hello, hi, how are you, what is your name, who are you, what can you do, help, what time is it, thanks, bye, i like your website, are you an ai, tell me a joke, a dragon, godzilla, a dinosaur, a giant cat, football, pizza, a dog, eiffel tower, earthquake, fire, a volcano, king kong, fireworks, test, testing, lol, ok, yes, no idea, play music, hire you, how much, download cv, write a poem, turn on the light, qwerty, lorem ipsum".split("|")
L3 = lambda s: [x.strip() for x in s.split(",") if x.strip()]
F = {k: [L3(x) for x in v.split("|")] for k, v in F.items()}
PRE, POS, POCO, MUCHO, SUMA, QUITA, OTRAS = ([L3(x) for x in v] for v in (PRE, POS, POCO, MUCHO, SUMA, QUITA, OTRAS))
RESTO = ["real", "sorpresa", "noche"]
COSAS = [k for k in F if k not in RESTO]


def limpia(s):
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def fnv(s):
    h = 2166136261
    for c in s.encode("ascii"):
        h = ((h ^ c) * 16777619) & 0xFFFFFFFF
    return (h ^ (h >> 15)) % CAS


def trozos(s):  # palabras, parejas de palabras seguidas y grupos de 3 a 5 letras
    p, r = limpia(s).split()[:24], set()
    for i, w in enumerate(p):
        r.add("w" + w)
        if i:
            r.add("p" + p[i - 1] + "_" + w)
        q = "<" + w + ">"
        for n in (3, 4, 5):
            for j in range(len(q) - n + 1):
                r.add(q[j:j + n])
    return sorted({fnv(x) for x in r})


def ensucia(s):  # faltas y prisas
    if random.random() < .45:
        return s
    s = list(s)
    for _ in range(1 + (random.random() < .3)):
        if len(s) < 5:
            break
        i, m = random.randrange(1, len(s) - 1), random.random()
        if m < .3:
            del s[i]
        elif m < .55:
            s[i], s[i + 1] = s[i + 1], s[i]
        elif m < .75:
            s.insert(i, s[i])
        else:
            s[i] = random.choice("aeiousrnltdc bvgjkhy")
    return "".join(s)


def frase():
    l, y = random.choices((0, 1, 2), (5, 2.5, 2.5))[0], set()
    az, r = lambda v: random.choice(v[l]), random.random()
    if r < .13:  # lo que no va con esto
        if random.random() < .12:  # teclazos
            return ' '.join(''.join(random.choice('abcdefghijklmnopqrstuvwxyz') for _ in range(random.randrange(2, 9))) for _ in range(random.randrange(1, 4))), y
        a = az(OTRAS)
        return (az(PRE) + " " + a if random.random() < .3 else a), y
    if r < .24:
        k = random.choice(RESTO)
        a = az(F[k])
        if random.random() < .25:
            a = az(PRE) + " " + a
        return (a + " " + az(POS) if random.random() < .25 else a), {k}
    k = random.choice(COSAS)
    a = az(F[k])
    if r < .34:
        corto = [x for x in F[k][l] if len(x.split()) < 3 and not re.search(r"^(que|sin|quita|sense|no|stop|puja|sube|inunda) ", x)] or F[k][l]
        a = " ".join((az(QUITA), random.choice(ART[l]), random.choice(corto)))
        return (a + " " + az(POS) if random.random() < .3 else a), {k, "quita"}
    y.add(k)
    if random.random() < .16:
        m = random.random() < .4
        a, _ = az(POCO if m else MUCHO) + " " + a, y.add("poco" if m else "mucho")
    if random.random() < .24:
        k2 = random.choice([x for x in COSAS if x != k])
        a, _ = a + " " + random.choice(Y[l]) + " " + random.choice(F[k2][l]), y.add(k2)
    if random.random() < .55:
        a = az(PRE) + " " + a
    if random.random() < .07:
        a, _ = az(SUMA) + " " + a, y.add("suma")
    if random.random() < .28:
        a += " " + az(POS)
    return a, y


def lote(n):
    I, O, Y_ = [], [], np.zeros((n, len(SAL)), "f4")
    for i in range(n):
        s, y = frase()
        t = trozos(ensucia(s)) or [0]
        O.append(len(I))
        I += t
        for k in y:
            Y_[i, SAL.index(k)] = 1
    return torch.tensor(I), torch.tensor(O), torch.tensor(Y_)


class Red(torch.nn.Module):
    def __init__(s):
        super().__init__()
        s.e, s.a, s.b = torch.nn.EmbeddingBag(CAS, DIM, mode="mean"), torch.nn.Linear(DIM, OCU), torch.nn.Linear(OCU, len(SAL))
        torch.nn.init.normal_(s.e.weight, 0, .3)

    def forward(s, i, o):
        return s.b(torch.nn.functional.dropout(torch.relu(s.a(s.e(i, o) * 4)), .15, s.training))


red, N, B = Red(), int(sys.argv[2]) if len(sys.argv) > 2 else 1300, 448
opt = torch.optim.AdamW(red.parameters(), 1e-2, weight_decay=1e-3)
plan = torch.optim.lr_scheduler.OneCycleLR(opt, 1.6e-2, total_steps=N)
for n in range(N):
    i, o, y = lote(B)
    per = torch.nn.functional.binary_cross_entropy_with_logits(red(i, o), y, pos_weight=torch.tensor(2.))
    opt.zero_grad(), per.backward(), opt.step(), plan.step()
    if n % 100 == 99:
        print(n + 1, "pérdida %.4f" % per.item(), flush=True)
red.eval()

# ---------------------------------------------------------------- a disco: 8 bits por peso
pesos, cab = b"", {"sal": SAL, "cas": CAS, "dim": DIM, "ocu": OCU, "esc": []}
for m in (red.e.weight, red.a.weight, red.a.bias, red.b.weight, red.b.bias):
    m = m.detach().numpy()
    e = float(np.abs(m).max()) / 127
    cab["esc"].append(round(e, 8))
    pesos += np.round(m / e).astype("i1").tobytes()
c = json.dumps(cab).encode()
with open(sys.argv[1], "wb") as f:
    f.write(struct.pack("<I", len(c)) + c + pesos)
print("%s: %.0f KB, %d pesos" % (sys.argv[1], (4 + len(c) + len(pesos)) / 1024, len(pesos)))
