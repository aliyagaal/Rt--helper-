
import streamlit as st
from typing import List, Tuple
import math
import json

st.set_page_config(page_title="Respiratory Therapy Helper (Study Only)", page_icon="🫁", layout="centered")

# -----------------------------
# Helpers
# -----------------------------

def abg_explainer(ph: float, paco2: float, hco3: float) -> List[str]:
    notes = []
    if ph < 7.35:
        status = "Acidemia"
    elif ph > 7.45:
        status = "Alkalemia"
    else:
        status = "Normal pH"
    notes.append(f"pH status: {status}")

    # Primary process (simple rules)
    primary = "Undetermined/normal"
    if status == "Acidemia":
        if paco2 > 45 and hco3 < 22:
            primary = "Mixed acidosis: respiratory (high CO₂) + metabolic (low HCO₃⁻)."
        elif paco2 > 45:
            primary = "Primary respiratory acidosis (high CO₂)."
        elif hco3 < 22:
            primary = "Primary metabolic acidosis (low HCO₃⁻)."
    elif status == "Alkalemia":
        if paco2 < 35 and hco3 > 26:
            primary = "Mixed alkalosis: respiratory (low CO₂) + metabolic (high HCO₃⁻)."
        elif paco2 < 35:
            primary = "Primary respiratory alkalosis (low CO₂)."
        elif hco3 > 26:
            primary = "Primary metabolic alkalosis (high HCO₃⁻)."
    else:
        # normal pH, look for mixed/near-normal
        if paco2 > 45 and hco3 > 26:
            primary = "Compensated respiratory acidosis pattern (study context)."
        elif paco2 < 35 and hco3 < 22:
            primary = "Compensated respiratory alkalosis pattern (study context)."
        else:
            primary = "Values near normal or mixed; check context."
    notes.append(primary)

    # Very rough respiratory compensation expectations (study-only)
    # Rules of thumb:
    # Acute resp acidosis: HCO3 rises ~1 mEq/L per +10 CO2
    # Chronic resp acidosis: HCO3 rises ~3.5 mEq/L per +10 CO2
    # Acute resp alkalosis: HCO3 falls ~2 mEq/L per -10 CO2
    # Chronic resp alkalosis: HCO3 falls ~5 mEq/L per -10 CO2
    delta_co2 = paco2 - 40.0
    if abs(delta_co2) >= 5:
        if delta_co2 > 0:
            exp_hco3_acute = 24 + (delta_co2/10.0)*1.0
            exp_hco3_chronic = 24 + (delta_co2/10.0)*3.5
            notes.append(f"Resp acidosis compensation (expected HCO₃⁻): acute≈{exp_hco3_acute:.1f}, chronic≈{exp_hco3_chronic:.1f} mEq/L.")
        else:
            exp_hco3_acute = 24 + (delta_co2/10.0)*2.0  # delta_co2 negative
            exp_hco3_chronic = 24 + (delta_co2/10.0)*5.0
            notes.append(f"Resp alkalosis compensation (expected HCO₃⁻): acute≈{exp_hco3_acute:.1f}, chronic≈{exp_hco3_chronic:.1f} mEq/L.")
        notes.append("Compare your measured HCO₃⁻ to the expected values to guess acute vs chronic (study-only).")

    notes.append("Educational tool only. Not for diagnosis or treatment.")
    return notes

def alveolar_po2(fiO2: float, pb: float, ph2o: float, paco2: float, rq: float=0.8) -> float:
    # PAO2 = FiO2*(Pb - PH2O) - PaCO2/RQ
    return fiO2*(pb - ph2o) - paco2/rq

def aa_gradient(pao2: float, pao2_art: float) -> float:
    return pao2 - pao2_art

def pf_ratio(pao2_art: float, fio2: float) -> float:
    if fio2 <= 0: 
        return float('nan')
    return pao2_art / fio2

def oxygenation_index(fio2: float, map_cmH2O: float, pao2_art: float) -> float:
    if pao2_art <= 0:
        return float('nan')
    return (fio2 * map_cmH2O * 100.0) / pao2_art

def rsbi(rr: float, vt_ml: float) -> float:
    vt_l = vt_ml/1000.0
    if vt_l <= 0: 
        return float('nan')
    return rr / vt_l

def dynamic_compliance(vt_ml: float, pip: float, peep: float) -> float:
    # Cdyn = VT / (PIP - PEEP) [mL/cmH2O]
    denominator = (pip - peep)
    if denominator <= 0: 
        return float('nan')
    return vt_ml / denominator

def simple_flashcards(text: str, max_cards: int=10) -> List[Tuple[str, str]]:
    # Very simple cloze: take sentences and blank the longest word (>6 letters)
    sentences = [s.strip() for s in text.replace("\n", " ").split(".") if s.strip()]
    cards = []
    for s in sentences:
        words = s.split()
        if len(words) < 6:
            continue
        longest = max(words, key=lambda w: len(w.strip(",;:()")))
        if len(longest) <= 6:
            continue
        blank = "_____"
        q = s.replace(longest, blank, 1)
        a = longest.strip(",;:()")
        cards.append((q, a))
        if len(cards) >= max_cards:
            break
    # If we couldn't form enough cloze cards, fall back to generic questions
    if not cards and sentences:
        for s in sentences[:max_cards]:
            q = f"What is the key point of: '{s[:80] + ('...' if len(s)>80 else '')}' ?"
            a = s
            cards.append((q, a))
    return cards

# -----------------------------
# UI
# -----------------------------

st.title("🫁 Respiratory Therapy Helper (Study Only)")
st.caption("Made for RT students. Educational use only — not for diagnosis or treatment.")

with st.sidebar:
    st.subheader("Quick Links")
    st.markdown("- ABG explainer\n- Vent practice ideas\n- RT calculators\n- Flashcards/quiz maker")
    st.info("⚠️ Do not enter any patient-identifying information. This tool is for learning only.")

tab1, tab2, tab3, tab4 = st.tabs(["ABG Explainer", "Vent Settings Practice", "RT Calculators", "Flashcards / Quiz"])

# --- Tab 1: ABG Explainer ---
with tab1:
    st.header("ABG Explainer")
    col1, col2, col3 = st.columns(3)
    with col1:
        ph = st.number_input("pH", value=7.40, step=0.01, format="%.2f")
        paco2 = st.number_input("PaCO₂ (mmHg)", value=40.0, step=1.0)
    with col2:
        hco3 = st.number_input("HCO₃⁻ (mEq/L)", value=24.0, step=0.5)
        pao2_art = st.number_input("PaO₂ (mmHg)", value=90.0, step=1.0)
    with col3:
        fio2 = st.number_input("FiO₂ (0.21–1.0)", value=0.21, min_value=0.0, max_value=1.0, step=0.01, format="%.2f")
        baro = st.number_input("Barometric Pressure Pb (mmHg)", value=760.0, step=1.0)
        ph2o = st.number_input("Water Vapor PH₂O (mmHg)", value=47.0, step=1.0)

    if st.button("Explain ABG", type="primary"):
        explanations = abg_explainer(ph, paco2, hco3)
        for line in explanations:
            st.write("• " + line)

        # Oxygenation side calcs
        p_alv = alveolar_po2(fio2, baro, ph2o, paco2)
        grad = aa_gradient(p_alv, pao2_art)
        pfr = pf_ratio(pao2_art, fio2)

        st.subheader("Oxygenation (study context)")
        st.write(f"Alveolar O₂ (PAO₂) ≈ **{p_alv:.1f}** mmHg")
        st.write(f"A–a Gradient ≈ **{grad:.1f}** mmHg")
        st.write(f"P/F Ratio ≈ **{pfr:.0f}**")
        st.caption("Rules of thumb: P/F < 300 = impaired; < 200 = moderate; < 100 = severe (ARDS severity context).")

# --- Tab 2: Vent Settings Practice ---
with tab2:
    st.header("Vent Settings Practice (study-only suggestions)")
    c1, c2 = st.columns(2)
    with c1:
        vt = st.number_input("Vt (mL)", value=450.0, step=10.0)
        rr = st.number_input("RR (breaths/min)", value=16.0, step=1.0)
        peep = st.number_input("PEEP (cmH₂O)", value=5.0, step=1.0)
        fio2_v = st.number_input("FiO₂ (0.21–1.0)", value=0.40, min_value=0.0, max_value=1.0, step=0.01, format="%.2f")
    with c2:
        ph_v = st.number_input("ABG pH", value=7.30, step=0.01, format="%.2f")
        paco2_v = st.number_input("ABG PaCO₂ (mmHg)", value=55.0, step=1.0)
        pao2_v = st.number_input("ABG PaO₂ (mmHg)", value=70.0, step=1.0)

    if st.button("Get Practice Suggestions"):
        minute_vent = (vt/1000.0) * rr  # L/min
        st.write(f"Estimated minute ventilation: **{minute_vent:.1f} L/min**")

        suggestions = []
        # CO2 / Ventilation
        if ph_v < 7.35 and paco2_v > 45:
            suggestions.append("pH low with high CO₂ → consider ↑ minute ventilation (↑RR first, or small ↑Vt if within safe limits).")
        elif ph_v > 7.45 and paco2_v < 35:
            suggestions.append("pH high with low CO₂ → consider ↓ minute ventilation (↓RR first).")
        else:
            suggestions.append("CO₂/pH not clearly off — reassess trend, deadspace, and patient effort.")

        # Oxygenation
        pfr_v = pf_ratio(pao2_v, fio2_v) if fio2_v > 0 else float('nan')
        if pao2_v < 60 or pfr_v < 300:
            if fio2_v < 0.60:
                suggestions.append("Low oxygenation → consider stepwise ↑FiO₂ (keep ≤0.60–0.70 when possible).")
            suggestions.append("If still low, consider ↑PEEP cautiously and reassess.")
        else:
            suggestions.append("Oxygenation acceptable; consider gradual ↓FiO₂ if stable.")

        # Safety reminders
        suggestions.append("Keep Vt ~6–8 mL/kg PBW for lung protection (study rule).")
        suggestions.append("Always pair changes with reassessment and clinical context.")

        st.subheader("Study Suggestions")
        for s in suggestions:
            st.write("• " + s)
        st.caption("Educational practice tool only. Not for patient management.")

# --- Tab 3: RT Calculators ---
with tab3:
    st.header("RT Calculators")
    st.markdown("Enter what you have; skip what you don't.")
    cc1, cc2 = st.columns(2)
    with cc1:
        fio2_c = st.number_input("FiO₂ (0.21–1.0)", value=0.50, min_value=0.0, max_value=1.0, step=0.01, format="%.2f")
        pao2_art_c = st.number_input("PaO₂ (mmHg)", value=80.0, step=1.0)
        paco2_c = st.number_input("PaCO₂ (mmHg)", value=40.0, step=1.0)
        pb_c = st.number_input("Barometric Pressure Pb (mmHg)", value=760.0, step=1.0)
        ph2o_c = st.number_input("PH₂O (mmHg)", value=47.0, step=1.0)
        map_c = st.number_input("Mean Airway Pressure MAP (cmH₂O)", value=12.0, step=0.5)
    with cc2:
        rr_c = st.number_input("RR (breaths/min)", value=18.0, step=1.0)
        vt_ml_c = st.number_input("Vt (mL)", value=480.0, step=10.0)
        pip_c = st.number_input("PIP (cmH₂O)", value=22.0, step=1.0)
        peep_c = st.number_input("PEEP (cmH₂O)", value=5.0, step=1.0)

    if st.button("Calculate"):
        p_alv_c = alveolar_po2(fio2_c, pb_c, ph2o_c, paco2_c)
        grad_c = aa_gradient(p_alv_c, pao2_art_c)
        pf_c = pf_ratio(pao2_art_c, fio2_c) if fio2_c > 0 else float('nan')
        oi_c = oxygenation_index(fio2_c, map_c, pao2_art_c)
        rsbi_c = rsbi(rr_c, vt_ml_c)
        cdyn = dynamic_compliance(vt_ml_c, pip_c, peep_c)
        min_vent = (vt_ml_c/1000.0) * rr_c

        st.subheader("Results")
        st.write(f"Alveolar O₂ (PAO₂): **{p_alv_c:.1f}** mmHg")
        st.write(f"A–a Gradient: **{grad_c:.1f}** mmHg")
        st.write(f"P/F Ratio: **{pf_c:.0f}**")
        st.write(f"Oxygenation Index (OI): **{oi_c:.1f}**")
        st.write(f"RSBI: **{rsbi_c:.0f}**")
        st.write(f"Dynamic Compliance (Cdyn): **{cdyn:.1f} mL/cmH₂O**")
        st.write(f"Minute Ventilation: **{min_vent:.1f} L/min**")

        st.caption("Study ranges: P/F <300 impaired, <200 moderate, <100 severe. RSBI <105 often favorable for SBT (context only).")

# --- Tab 4: Flashcards / Quiz ---
with tab4:
    st.header("Flashcards / Quiz Maker")
    user_text = st.text_area("Paste lecture notes or textbook text (no PHI).", height=200, placeholder="Paste text here...")
    max_cards = st.slider("Number of cards", 5, 20, 10)
    if st.button("Create Cards"):
        cards = simple_flashcards(user_text, max_cards=max_cards)
        if not cards:
            st.warning("Couldn't form cards from the text. Try longer notes.")
        else:
            st.subheader("Cards")
            for i, (q, a) in enumerate(cards, 1):
                with st.expander(f"Card {i}: {q}"):
                    st.write(f"**Answer:** {a}")
            # Offer download
            blob = json.dumps([{"question": q, "answer": a} for q, a in cards], indent=2)
            st.download_button("Download cards as JSON", blob, file_name="rt_flashcards.json", mime="application/json")

st.divider()
st.caption("© RT Helper — educational use only. Always follow your program, preceptor, and institutional guidelines.")
