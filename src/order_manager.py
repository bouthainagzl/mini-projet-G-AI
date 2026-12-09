"""Multi-turn ordering. One OrderSession = one customer conversation with one restaurant.
Everything here is deterministic Python (rules + lexicon). Prices come from pricing.py only."""
import re
from .language import (clean, has, contains_phrase, detect_language, LEX, NUM, MENU_SPELL, ZONE_SPELL, AR_DIGITS)
from .pricing import compute_totals
from .validation import validate_ticket

NUMC = {clean(k): v for k, v in NUM.items()}
SPELLC = {clean(k): v for k, v in MENU_SPELL.items()}
SPLIT = re.compile(r"\s+(?:et|w|و)\s+|[,،+;]", re.I)
PHONE = re.compile(r"(?<!\d)0[567](?:[ .\-]?\d){8}(?!\d)")
ORDER_VERBS = ["veux", "voudrais", "prends", "prend", "commande", "bghit", "بغيت", "نبغي", "nbghi", "ndir", "je prends"]
QUESTION_KEYS = ["prix", "ingredients", "allergenes", "horaires", "promotion", "paiement"]
SIZE_ORDER = ["small", "medium", "large"]

# --- reply templates (fr / ar = Darja in Arabic script / arz = Arabizi) ---
TXT = {
 "fr": dict(ask_item="Que souhaitez-vous commander chez {r} ? (pizza ou boisson du menu)", ask_size="Quelle taille pour « {i} » ? ({s})",
   ask_qty="Combien de « {i} » souhaitez-vous ?", ask_address="Souhaitez-vous autre chose ? Sinon, donnez-moi votre adresse de livraison (quartier). Zones : {z}.",
   ask_phone="Quel est votre numéro de téléphone ?", ask_confirm="Confirmez-vous cette commande ? (oui / non)", head="Récapitulatif de votre commande chez {r} :",
   sub="Sous-total", disc="Réduction", deliv="Livraison", total="TOTAL", free="gratuite", addr="Adresse", phone="Téléphone", unit="DA",
   done_ok="✅ Commande confirmée. Merci et bon appétit !", done_no="Commande annulée. À bientôt !", done_already="Cette commande est terminée. Démarrez une nouvelle commande.",
   refused_item="Désolé, « {x} » n'est pas au menu de {r}.", refused_ing="Désolé, je ne peux pas modifier la recette avec « {x} » : seuls les ingrédients de la recette peuvent être retirés.",
   size_na="La taille demandée n'existe pas pour « {i} ». Tailles disponibles : {s}.", out_zone="Désolé, nous ne livrons pas à cet endroit. Zones : {z}.",
   unknown_zone="Je n'ai pas reconnu votre quartier. Zones desservies : {z}.", bad_phone="Ce numéro n'est pas valide (ex : 0555 12 34 56).",
   not_understood="Je n'ai pas compris. Pouvez-vous reformuler ?", removed_drink="D'accord, boisson retirée.", removed_ing="D'accord : sans {x}.", set_qty="D'accord, quantité mise à jour.",
   removed_item="D'accord, « {i} » retiré.", nothing_to_remove="Il n'y a rien à retirer."),
 "ar": dict(ask_item="واش تحب تطلب عند {r}؟ (بيتزا ولا مشروب من المنيو)", ask_size="أي حجم لـ « {i} »؟ ({s})", ask_qty="شحال بغيت من « {i} »؟",
   ask_address="تحب شي حاجة أخرى؟ ولا عطيني العنوان (الحي) تاع التوصيل. المناطق: {z}.", ask_phone="واش هو رقم التليفون تاعك؟", ask_confirm="تأكد الطلب؟ (نعم / لا)",
   head="ملخص الطلب عند {r}:", sub="المجموع الجزئي", disc="التخفيض", deliv="التوصيل", total="المجموع", free="مجاني", addr="العنوان", phone="الهاتف", unit="دج",
   done_ok="✅ تم تأكيد الطلب. بالصحة!", done_no="تم إلغاء الطلب. بسلامة!", done_already="هذا الطلب انتهى. ابدأ طلب جديد.",
   refused_item="سمحلي، « {x} » ماشي كاين في منيو {r}.", refused_ing="سمحلي، ما نقدرش نبدل الوصفة بـ « {x} »: نقدر غير ننحي مكون من الوصفة.",
   size_na="هاد الحجم ماشي كاين لـ « {i} ». الأحجام: {s}.", out_zone="سمحلي، ما نوصلوش لهاد البلاصة. المناطق: {z}.", unknown_zone="ما عرفتش الحي. المناطق: {z}.",
   bad_phone="الرقم ماشي صحيح (مثال: 0555 12 34 56).", not_understood="ما فهمتش، عاود من فضلك.", removed_drink="واخا، نحيت المشروب.", removed_ing="واخا: بلا {x}.", set_qty="واخا، بدلت الكمية.",
   removed_item="واخا، نحيت « {i} ».", nothing_to_remove="ما كاين والو ننحيه."),
 "arz": dict(ask_item="Wach tebghi tcommandi 3and {r}? (pizza wla machroub mel menu)", ask_size="Ch7al el taille l « {i} »? ({s})", ask_qty="Ch7al bghiti men « {i} »?",
   ask_address="Tebghi chi 7aja okhra? Wla 3tini l 3anwan (el 7ay) dyal tawsil. Zones: {z}.", ask_phone="Wach howa numero dyalek?", ask_confirm="Confirmi la commande? (ey / non)",
   head="Récap dyal la commande 3and {r}:", sub="Sous-total", disc="Réduction", deliv="Tawsil", total="TOTAL", free="gratuit", addr="3anwan", phone="Téléphone", unit="DA",
   done_ok="✅ Commande confirmée. Sa7a w hna!", done_no="Commande annulée. Bslama!", done_already="Had la commande salat. Bda commande jdida.",
   refused_item="Sma7li, « {x} » machi kayen f menu dyal {r}.", refused_ing="Sma7li, ma nqdarch nbeddel la recette b « {x} »: nqder ghir nna7i ingrédient men la recette.",
   size_na="Had la taille machi kayna l « {i} ». Tailles: {s}.", out_zone="Sma7li, ma nwaslouch l had el blasa. Zones: {z}.", unknown_zone="Ma 3rafch el 7ay. Zones: {z}.",
   bad_phone="Numero machi s7i7 (ex: 0555 12 34 56).", not_understood="Ma fhemtch, 3awed men fadlek.", removed_drink="Wakha, na7it el machroub.", removed_ing="Wakha: bla {x}.", set_qty="Wakha, beddelt la quantité.",
   removed_item="Wakha, na7it « {i} ».", nothing_to_remove="Ma kayen walou nna7ih."),
}
SIZE_LABEL = {"fr": dict(small="petite", medium="moyenne", large="grande", standard="standard"),
              "ar": dict(small="صغيرة", medium="متوسطة", large="كبيرة", standard="عادي"),
              "arz": dict(small="sghira", medium="mwasta", large="kbira", standard="standard")}

class OrderSession:
    def __init__(self, restaurant, qa_callback=None):
        self.r = restaurant
        self.menu = restaurant["menu"]
        self.lines = []            # [{product_id, size, quantity, removed_ingredients}]
        self.zone = None; self.address = None; self.phone = None
        self.status = "incomplete"
        self.lang = "fr"; self.flags = []; self.msgs = []
        self.qa = qa_callback
        # phrases that identify each menu item (name + aliases + Arabic/Arabizi spellings)
        self.phrases = {m["id"]: sorted({clean(m["name"])} | {clean(a) for a in m["aliases"]} | {clean(x) for x in SPELLC.get(clean(m["name"]), [])},
                                        key=len, reverse=True) for m in self.menu}
        self.ing_map = {}          # cleaned ingredient word -> menu spelling
        for m in self.menu:
            for ing in m["ingredients"]: self.ing_map[clean(ing)] = ing
        for key in ("oignon", "olives", "champignons", "poivron", "maïs", "cornichons", "harissa", "mozzarella"):
            for sp in LEX.get(key, []): self.ing_map[clean(sp)] = key if key != "maïs" else "maïs"

    # ---------- helpers ----------
    def t(self, key, **kw): return TXT[self.lang][key].format(**kw)
    def item(self, pid): return next(m for m in self.menu if m["id"] == pid)
    def zones_text(self): return ", ".join(z["zone"] for z in self.r["delivery_zones"])
    def sizes_text(self, m): return ", ".join(f"{SIZE_LABEL[self.lang][s]} {p} {TXT[self.lang]['unit']}" for s, p in m["sizes"].items())

    def find_mentions(self, seg):
        """Return list of (menu item, matched phrase)."""
        found = []
        for m in self.menu:
            for ph in self.phrases[m["id"]]:
                if contains_phrase(seg, ph): found.append((m, ph)); break
        # drop an item whose phrase is contained in a longer matched phrase of another item
        return [(m, p) for m, p in found if not any(p != p2 and contains_phrase(p2, p) for _, p2 in found)]

    def find_qty(self, seg):
        for tok in seg.split():
            if tok in NUMC: return NUMC[tok]
        return None

    def find_size(self, seg):
        for s in SIZE_ORDER:
            if has(seg, s): return s
        return None

    def find_ingredients(self, seg):
        return [v for k, v in self.ing_map.items() if contains_phrase(seg, k)]

    def find_zone(self, norm):
        for z, sp in ZONE_SPELL.items():
            if any(contains_phrase(norm, clean(x)) for x in sp): return z
        return None

    def pending_size(self):  return [l for l in self.lines if l["size"] is None]
    def pending_qty(self):   return [l for l in self.lines if l["quantity"] is None]
    def last_pizza(self):
        pz = [l for l in self.lines if self.item(l["product_id"])["category"] == "pizza"]
        return pz[-1] if pz else None

    # ---------- main entry ----------
    def handle(self, text):
        self.flags = []; self.msgs = []
        self.lang = detect_language(text); self.lang = "fr" if self.lang == "mixed" else self.lang
        if self.status in ("confirmed", "cancelled"):
            return self.result(self.t("done_already"))
        raw = text.translate(AR_DIGITS)
        # 1. phone number
        digits_msg = bool(re.search(r"\d{4,}", raw))
        m = PHONE.search(raw)
        if m: self.phone = re.sub(r"\D", "", m.group()); raw = raw.replace(m.group(), " ")
        elif self.awaiting() == "phone" and digits_msg:
            self.flags.append("invalid_phone"); self.msgs.append(self.t("bad_phone"))
        norm = clean(raw)
        # 2. is it a question (price, hours...) and not an order?
        wants_question = any(has(norm, k) for k in QUESTION_KEYS) or (has(norm, "livraison") and self.awaiting() != "address")
        has_order_verb = any(contains_phrase(norm, clean(v)) for v in ORDER_VERBS)
        if wants_question and not has_order_verb and self.qa and not m:
            ans = self.qa(text)
            self.flags.append("question")
            return self.result(ans + "\n\n" + self.prompt())
        # 3. delivery zone
        zone = self.find_zone(norm)
        if zone:
            if zone in [z["zone"] for z in self.r["delivery_zones"]]:
                self.zone = zone; self.address = text.strip()
            else:
                self.flags.append("out_of_zone"); self.msgs.append(self.t("out_zone", z=self.zones_text()))
        elif self.awaiting() == "address" and not m:
            if not any(self.find_mentions(s) or self.find_qty(s) or self.find_size(s) for s in [norm]):
                self.flags.append("unknown_zone"); self.msgs.append(self.t("unknown_zone", z=self.zones_text()))
        # 4. basket content (items, quantity, size, removals)
        changed = self.parse_content(raw, norm)
        # 5. confirmation answer
        if self.awaiting() == "confirm" and not changed and not zone and not m:
            toks = norm.split()
            yes = has(norm, "yes")
            no = has(norm, "no") and (len(toks) <= 3 or any(contains_phrase(norm, w) for w in ("annule", "annuler", "cancel", "الغي")))
            if no: self.status = "cancelled"; return self.result(self.t("done_no"))
            if yes: return self.confirm()
        if not self.flags and not changed and not zone and not m and self.awaiting() != "confirm" and not self.msgs:
            self.msgs.append(self.t("not_understood"))
        return self.result(self.prompt() if self.status not in ("confirmed", "cancelled") else "")

    def parse_content(self, raw, norm):
        """Updates the basket from one message. Returns True if the basket changed."""
        change_word = has(norm, "change")
        changed = False
        for seg in [clean(s) for s in SPLIT.split(raw)]:
            if not seg: continue
            # unsupported extra ingredient ("avec ananas") is refused
            for w in LEX["add"]:
                mm = re.search(r"(?<!\w)(?:و|ل|ب)?" + re.escape(clean(w)) + r"(?!\w)", seg)
                if mm:
                    rest = seg[mm.end():].strip()
                    if rest and not self.find_mentions(rest):
                        self.flags.append("refused_ingredient"); self.msgs.append(self.t("refused_ing", x=rest.replace("de l'", "").replace("du ", "").strip()))
                        seg = seg[:mm.start()].strip()
                    break
            if not seg: continue
            mentions = self.find_mentions(seg)
            rm = has(seg, "remove")
            tmp = seg
            for _, ph in mentions: tmp = tmp.replace(ph, " ")
            qty, size = self.find_qty(tmp), self.find_size(tmp)
            drink_word = has(seg, "drink")
            ings = self.find_ingredients(seg[re.search(r"(?<!\w)" + "|".join(re.escape(clean(w)) for w in LEX["remove"]) + r"(?!\w)", seg).end():]) if rm and re.search(r"(?<!\w)" + "|".join(re.escape(clean(w)) for w in LEX["remove"]) + r"(?!\w)", seg) else []
            # --- removals ---
            if rm and drink_word and not mentions:
                drinks = [l for l in self.lines if self.item(l["product_id"])["category"] == "boisson"]
                if drinks:
                    self.lines = [l for l in self.lines if l not in drinks]; self.msgs.append(self.t("removed_drink")); changed = True
                else: self.msgs.append(self.t("nothing_to_remove"))
                continue
            if rm and mentions and not ings:
                for it, _ in mentions:
                    before = len(self.lines); self.lines = [l for l in self.lines if l["product_id"] != it["id"]]
                    if len(self.lines) < before: self.msgs.append(self.t("removed_item", i=it["name"])); changed = True
                continue
            if rm and not mentions:
                target = self.last_pizza()
                if target is None: self.msgs.append(self.t("nothing_to_remove")); continue
                if not ings:
                    self.flags.append("refused_ingredient"); self.msgs.append(self.t("refused_ing", x=seg)); continue
                for ing in ings:
                    if ing in self.item(target["product_id"])["ingredients"]:
                        if ing not in target["removed_ingredients"]: target["removed_ingredients"].append(ing)
                        self.msgs.append(self.t("removed_ing", x=ing)); changed = True
                    else:
                        self.flags.append("refused_ingredient"); self.msgs.append(self.t("refused_ing", x=ing))
                continue
            # --- adding / changing items ---
            if mentions:
                for it, _ in mentions:
                    sz = size
                    if len(it["sizes"]) == 1: sz = "standard"
                    elif sz is not None and sz not in it["sizes"]:
                        self.flags.append("size_unavailable"); self.msgs.append(self.t("size_na", i=it["name"], s=self.sizes_text(it))); sz = None
                    existing = [l for l in self.lines if l["product_id"] == it["id"]]
                    if existing and change_word:                     # "en fait, deux Chawarma" -> set, do not add
                        l = existing[-1]
                        if qty is not None: l["quantity"] = qty
                        if sz is not None: l["size"] = sz
                    else:
                        removed = [i for i in ings if i in it["ingredients"]] if rm else []
                        same = [l for l in existing if l["size"] == sz and l["removed_ingredients"] == removed]
                        if same and qty is not None and sz is not None and same[0]["quantity"] is not None: same[0]["quantity"] += qty
                        else: self.lines.append(dict(product_id=it["id"], size=sz, quantity=qty, removed_ingredients=removed))
                    changed = True
                continue
            # --- loose information: size / quantity without naming an item ---
            if qty is not None or size is not None:
                ps, pq = self.pending_size(), self.pending_qty()
                if size is not None and ps and size in self.item(ps[-1]["product_id"])["sizes"]:
                    ps[-1]["size"] = size; changed = True
                    if qty is not None and pq: pq[-1]["quantity"] = qty
                elif qty is not None and pq: pq[-1]["quantity"] = qty; changed = True
                elif change_word and self.lines and qty is not None:
                    self.lines[-1]["quantity"] = qty; self.msgs.append(self.t("set_qty")); changed = True
                    if size is not None and size in self.item(self.lines[-1]["product_id"])["sizes"]: self.lines[-1]["size"] = size
                elif size is not None and change_word and self.lines:
                    if size in self.item(self.lines[-1]["product_id"])["sizes"]: self.lines[-1]["size"] = size; changed = True
                elif has(seg, "pizza") and not ps and not pq:
                    self.flags.append("refused_item"); self.msgs.append(self.t("refused_item", x=self.guess_name(seg), r=self.r["name"]))
            elif (has(seg, "pizza") or any(contains_phrase(seg, clean(v)) for v in ORDER_VERBS)) and not self.pending_size() and not self.pending_qty():
                self.flags.append("refused_item"); self.msgs.append(self.t("refused_item", x=self.guess_name(seg), r=self.r["name"]))
        return changed

    def guess_name(self, seg):
        stop = set(LEX["pizza"]) | {clean(v) for v in ORDER_VERBS} | {"je", "une", "un", "la", "le", "grande", "moyenne", "petite", "salam", "bonjour", "s'il", "plait", "alors", "aussi", "sil", "vous", "svp"}
        words = [w for w in seg.split() if w not in stop and not w.isdigit() and clean(w) not in NUMC]
        return " ".join(words) or seg

    # ---------- state ----------
    def awaiting(self):
        if not self.lines: return "item"
        if self.pending_size(): return "size"
        if self.pending_qty(): return "quantity"
        if self.zone is None: return "address"
        if self.phone is None: return "phone"
        if self.status == "confirmed": return "done"
        return "confirm"

    def prompt(self):
        a = self.awaiting()
        if a == "item": return self.t("ask_item", r=self.r["name"])
        if a == "size": it = self.item(self.pending_size()[0]["product_id"]); return self.t("ask_size", i=it["name"], s=self.sizes_text(it))
        if a == "quantity": return self.t("ask_qty", i=self.item(self.pending_qty()[0]["product_id"])["name"])
        if a == "address": return self.t("ask_address", z=self.zones_text())
        if a == "phone": return self.t("ask_phone")
        return self.summary() + "\n\n" + self.t("ask_confirm")

    def totals(self):
        done = [l for l in self.lines if l["size"] is not None and l["quantity"] is not None]
        return compute_totals(self.r, done, self.zone)

    def ticket_dict(self):
        tot = self.totals()
        complete = self.awaiting() in ("confirm", "done")
        status = self.status if self.status in ("confirmed", "cancelled") else ("awaiting_confirmation" if complete else "incomplete")
        return dict(restaurant_id=self.r["id"], items=[dict(l) for l in self.lines if l["size"] and l["quantity"]],
                    customer=dict(zone=self.zone, address=self.address, phone=self.phone), status=status,
                    subtotal=tot["subtotal"], discount=tot["discount"], delivery_charge=tot["delivery_charge"], total=tot["total"])

    def summary(self):
        tot = self.totals(); u = TXT[self.lang]["unit"]
        out = [self.t("head", r=self.r["name"])]
        for l in tot["lines"]:
            lab = SIZE_LABEL[self.lang][l["size"]]
            rem = next((x["removed_ingredients"] for x in self.lines if x["product_id"] == l["product_id"] and x["size"] == l["size"]), [])
            out.append(f"• {l['quantity']} × {l['name']} ({lab}){' — sans ' + ', '.join(rem) if rem else ''} : {l['price']} {u}")
        out.append(f"{self.t('sub')} : {tot['subtotal']} {u}")
        if tot["discount"]: out.append(f"{self.t('disc')} : -{tot['discount']} {u}")
        out.append(f"{self.t('deliv')} ({self.zone}) : " + (self.t("free") if tot["delivery_charge"] == 0 else f"{tot['delivery_charge']} {u}"))
        out.append(f"**{self.t('total')} : {tot['total']} {u}**")
        out.append(f"{self.t('addr')} : {self.address} | {self.t('phone')} : {self.phone}")
        return "\n".join(out)

    def confirm(self):
        ticket, errs = validate_ticket(self.r, self.ticket_dict() | {"status": "confirmed"})
        if errs: return self.result("Erreur de validation : " + "; ".join(errs))
        self.status = "confirmed"
        return self.result(self.t("done_ok"))

    def result(self, reply):
        reply = "\n".join(self.msgs + [reply]) if reply else "\n".join(self.msgs)
        return dict(reply=reply, awaiting=self.awaiting() if self.status not in ("confirmed", "cancelled") else "done",
                    flags=list(self.flags), ticket=self.ticket_dict())
