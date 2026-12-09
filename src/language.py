"""Language layer: normalises French / Darja (Arabic script) / Arabizi text into canonical French keywords.
No model needed: a small hand-written lexicon. Used by retrieval and by the order parser."""
import re, unicodedata

def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")

AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

def clean(text):
    """lowercase, remove accents/diacritics, unify Arabic letters, keep letters and digits."""
    t = text.translate(AR_DIGITS).lower()
    t = re.sub(r"[\u064b-\u0652\u0640]", "", t)                       # Arabic diacritics, tatweel
    t = t.replace("ڤ", "ق").replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    t = strip_accents(t).replace("’", "'")
    t = re.sub(r"[^\w%']+", " ", t)
    return re.sub(r"\s+", " ", t).strip()

# canonical word -> spellings (already in 'clean' form). Multi-word spellings are allowed.
LEX = {
 # intents
 "prix": ["prix","tarif","combien","chhal","ch7al","chal","shhal","shal","kadech","9adech","taman","thaman","سعر","ثمن","شحال","كاش","بقداش","قداش","بشحال"],
 "ingredients": ["ingredients","ingredient","composition","contient","makounat","makonat","kayen","kayna","wach kayen","مكونات","كاين","كاينه","فيها","واش كاين"],
 "allergenes": ["allergene","allergenes","allergie","allergies","gluten","glutin","alerjik","حساسيه","غلوتين"],
 "horaires": ["horaires","horaire","ouvert","ouvre","ouverture","ferme","fermeture","heure","heures","yefta7","yeftah","ysedou","ysed","ysdou","yesdou","wa9tach","waqtach","fta7","sa3a","sa3at","يفتح","يسدو","يسد","وقتاش","ساعه","ساعات","مفتوح"],
 "livraison": ["livraison","livrer","livre","tawsil","twsil","tawsel","توصيل","التوصيل","نوصل","livraisons","delivery","zone","zones"],
 "promotion": ["promotion","promotions","promo","promos","reduction","remise","gratuite","gratuit","offre","offres","tkhfid","تخفيض","عرض","عروض","مجانا","مجاني","مجانيه"],
 "paiement": ["paiement","payer","payement","cash","especes","دفع","كاش"],
 # sizes
 "small": ["petite","petit","sghira","sghir","small","صغيره","صغير","صغيرة"],
 "medium": ["moyenne","moyen","medium","mwasta","mouwasta","wasta","متوسطه","متوسط","وسط"],
 "large": ["grande","grand","kbira","kbir","large","كبيره","كبير","الكبيره","الكبير"],
 # actions
 "yes": ["oui","ouais","ok","okay","d'accord","daccord","confirme","confirmer","confirmi","valide","valider","yes","ey","eyh","iyeh","iyyeh","iyah","ih","ah","waah","wah","nam","aywa","ayh","نعم","ايه","اه","واه","اكد","اكيد","موافق","تمام","صح"],
 "no": ["non","nn","no","la","lala","laa","annule","annuler","annulation","cancel","ma3labalich","ماشي","لا","لالا","الغي","الغاء","كنسل"],
 "remove": ["sans","enleve","enlever","retire","retirer","supprime","supprimer","remove","bla","bela","blach","bdoun","ma bghitch","mabghitch","bghitch","بلا","بدون","نحي","نحيلي","بلاش","حيد","ما بغيتش","مابغيتش"],
 "add": ["avec","ajoute","ajouter","rajoute","zid","zidli","extra","زيد","زيدلي","مع","ضيف"],
 "change": ["finalement","plutot","en fait","enfait","actually","khalli","khali","khalih","khaliha","khalihom","khalliha","khallihom","walla","wella","ou bien","change","changer","mets","mettre","met","ولا","خلي","خليها","خليهم","خليه","بدل","غير","نبدل","finalement"],
 "drink": ["boisson","boissons","drink","soda","machroub","mashrub","machrob","مشروب","المشروب","مشروبات"],
 "pizza": ["pizza","pizzas","pitza","بيتزا","بيتزات"],
 "please": ["svp","stp","please","min fadlek","من فضلك"],
 # ingredient canon (used for removal)
 "oignon": ["oignon","oignons","bassla","basla","bsal","bassal","بصل","بصله","البصل"],
 "olives": ["olive","olives","zitoun","zitoune","zitun","زيتون","الزيتون"],
 "champignons": ["champignon","champignons","fatr","فطر","الفطر"],
 "poivron": ["poivron","poivrons","felfel","فلفل","الفلفل"],
 "maïs": ["mais","dra","ذره","الذره"],
 "cornichons": ["cornichon","cornichons","tourchi","طورشي"],
 "mozzarella": ["mozzarella","mozarella"],
 "harissa": ["harissa","هريسه"],
 "thon_i": [],
}
# quantity words
NUM = {"un":1,"une":1,"1":1,"wa7ed":1,"wahed":1,"wa7da":1,"wahda":1,"وحد":1,"وحده":1,"واحد":1,"واحده":1,
       "deux":2,"2":2,"zouj":2,"zoudj":2,"zoj":2,"jouj":2,"زوج":2,"جوج":2,"اثنين":2,"2":2,
       "trois":3,"3":3,"tlata":3,"tleta":3,"ثلاثه":3,"تلاته":3,"تلاتة":3,"ثلاثة":3,
       "quatre":4,"4":4,"reb3a":4,"rab3a":4,"اربعه":4,"اربعة":4,"ربعه":4,
       "cinq":5,"5":5,"khamsa":5,"khamsa":5,"خمسه":5,"خمسة":5}
# Arabic-script / arabizi spellings of menu words -> canonical French name used in the menu aliases
MENU_SPELL = {
 "margherita":["مارغريتا","مارجريتا","margarita","margherita"],
 "reine":["رين","الرين","ريان","reine"],
 "4 fromages":["quatre fromages","4 fromages","4 fromage","اربعه جبن","رباعي","rbaa"],
 "thon":["thon","تون","التون"],
 "vegetarienne":["vegetarienne","vegetarian","veggie","نباتيه","خضره","khodra"],
 "pepperoni":["pepperoni","peperoni","بيبروني","بيبيروني"],
 "chawarma":["chawarma","shawarma","chawerma","shawerma","chaorma","شاورما","الشاورما","شاورمه"],
 "merguez":["merguez","merguaz","mergaz","ميرقاز","ميرقاس","مرقاز","الميرقاز"],
 "poulet bbq":["poulet bbq","barbecue","bbq","بي بي كيو"],
 "napolitaine":["napolitaine","nabolitan","نابوليتان","نابوليتانا"],
 "calzone":["calzone","كالزوني","كالزون"],
 "fruits de mer":["fruits de mer","fruit de mer","فريدومير","فروي دو مير"],
 "poulet champignons":["poulet champignons","poulet champignon"],
 "orientale":["orientale","اورييونتال","شرقيه"],
 "viande hachee":["viande hachee","hachee","لحم مفروم","كفته"],
 "pizza nutella":["nutella","نوتيلا","نيوتيلا"],
 "kebab":["kebab","kabab","كباب"],
 "saumon":["saumon","somon","سومون","سلمون"],
 "poulet moutarde":["poulet moutarde","moutarde"],
 "quatre saisons":["quatre saisons","4 saisons","اربع فصول"],
 "tiramisu":["tiramisu","تيراميسو"],
 "flan caramel":["flan caramel","flan","فلان"],
 "coca-cola 33cl":["coca","coca cola","cocacola","coca-cola","كوكا","كوكاكولا","كوكا كولا"],
 "fanta 33cl":["fanta","فانتا"],
 "hamoud selecto 33cl":["selecto","hamoud","سيلكتو","حمود"],
 "eau minerale 50cl":["eau","eau minerale","الما","ماء","لماء","lma"],
 "ice tea peche 33cl":["ice tea","icetea","ice-tea","اس تي","ايس تي"],
}
# restaurants
REST_SPELL = {"R1":["el aures","aures","pizzeria el aures","اوراس","الاوراس","اوراس"],
              "R2":["timgad","تيمقاد","تيمقاد","تمقاد","timqad"],
              "R3":["belezma","بلزمه","بلزمة","بلازمه","belazma"]}
# delivery zones (canonical clean name -> spellings)
ZONE_SPELL = {"Centre-ville":["centre ville","centre-ville","centre","wast el bled","وسط المدينه","وسط البلاد","وسط"],
 "Bouakal":["bouakal","bou3akal","bouaakal","بوعقال","بو عقال","بوعكال"],
 "Parc à Fourrage":["parc a fourrage","parc fourrage","parc a fourage","بارك فوراج","بارك"],
 "Route de Biskra":["route de biskra","route biskra","tariq biskra","طريق بسكره","طريق بسكرة","بسكره","biskra"],
 "Kechida":["kechida","kechidah","كشيده","قشيدة","كشيدة","قشيده"],
 "Cité 1005 Logements":["cite 1005","1005 logements","1005","cite 1005 logements","1005 لوجمو","1005"],
 "Hamla":["hamla","حمله","حملة"],
 "Tamechit":["tamechit","tamachit","تامشيت","تمشيت"]}
DARJA_MARKERS = {"chhal","ch7al","wach","3and","3andkom","bghit","bghitch","kayen","kayna","tawsil","sghira","kbira","zouj","khalli","walla","bla","bassla","waah","ey","ghir","kol","f","l","w","machi","dyal","ndir","nkhdem","hna","wa9tach","yesdou","ysedou"}
FR_MARKERS = {"le","la","les","un","une","des","de","du","je","pizza","quel","quels","quelle","quelles","est","prix","livraison","chez","avec","sans","voudrais","veux","ingredients","taille","grande","petite","moyenne","a","à","et","y","il","contient","heure"}

STOP = {"les","des","est","sont","quel","quels","quelle","quelles","chez","que","qui","quoi","dans","pour","avec","sans","une","the","contient","pizzeria","pizza","wach","w","ghir","kol","combien","salam","bonjour","taille","alors","svp","your","pizzas","est-ce","ils","elle","elles","vous","nous","votre","vos","ont","fait","faites","donne","donnez","moi","mon","ton","ses","aux","par","sur","comme","tous","toutes","cette","ces","aussi","mais","ou","ni","car","donc","or","que","qu","aurait","avez","avoir","etre","y","il","elle","de","du","la","le","un"}

def contains_phrase(norm, phrase):
    prefix = r"(?:و|ف|ب|ل|ال|لل|وال|فال|بال)?" if re.match(r"[\u0600-\u06FF]", phrase) else ""
    return re.search(r"(?<!\w)" + prefix + re.escape(phrase) + r"(?!\w)", norm) is not None

def has(norm, key):
    return any(contains_phrase(norm, clean(w)) for w in LEX[key])

def detect_language(text):
    if re.search(r"[\u0600-\u06FF]", text): return "ar"
    toks = set(clean(text).split())
    d = len(toks & DARJA_MARKERS) + sum(1 for t in toks if re.search(r"[a-z][2379]|[2379][a-z]", t))
    f = len(toks & FR_MARKERS)
    if d and f >= 3: return "mixed"
    if d >= 1: return "arz"
    return "fr"

def canonical_tokens(text):
    """Turn any supported text into a list of canonical French tokens (for BM25 search)."""
    n = clean(text); out = []
    for key, spellings in LEX.items():
        if key in ("yes","no","remove","add","change","please"): continue
        if any(contains_phrase(n, clean(s)) for s in spellings): out.append(key)
    for name, spellings in MENU_SPELL.items():
        if any(contains_phrase(n, clean(s)) for s in spellings): out.extend(name.split())
    for rid, spellings in REST_SPELL.items():
        if any(contains_phrase(n, clean(s)) for s in spellings): out.append("resto" + rid)
    for z, spellings in ZONE_SPELL.items():
        if any(contains_phrase(n, clean(s)) for s in spellings): out.extend(clean(z).split())
    out += [t for t in n.split() if re.search(r"[a-z]", t) and len(t) > 2 and t not in STOP and not re.search(r"\d[a-z]|[a-z]\d", t)]
    for day, spells in {"vendredi":["vendredi","jem3a","jemaa","الجمعه","الجمعة"],"samedi":["samedi","sebt","السبت"]}.items():
        if any(contains_phrase(n, clean(s)) for s in spells): out.append(day)
    return out
