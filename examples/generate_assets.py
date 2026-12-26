"""Generate default-scenario SVG/PNG summary charts."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/"src"))
from retrofit_simulator.model import RetrofitInputs, compare_options

def main():
    results=compare_options(RetrofitInputs())
    labels=["Existing gas","Fabric + gas","Heat pump","HP + solar","HP + solar + battery"]
    bills=[float(r["annual_bill_gbp"]) for r in results]; co2=[float(r["operational_co2_kg"]) for r in results]
    # SVG (GitHub-safe)
    width,height=1400,760; maxbill=max(bills); maxco2=max(co2); parts=[]
    parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">')
    parts.append('<rect width="100%" height="100%" fill="white"/><g font-family="Arial,sans-serif" fill="#17324a">')
    parts.append('<text x="60" y="65" font-size="38" font-weight="700">Default scenario: annual bill and operational CO₂e</text>')
    parts.append('<text x="60" y="105" font-size="22">95 m² Crewe/North-West semi · screening assumptions · export credited at grid factor</text>')
    for i,(label,bill,carbon) in enumerate(zip(labels,bills,co2)):
        y=150+i*105
        parts.append(f'<text x="60" y="{y+28}" font-size="23" font-weight="700">{label}</text>')
        parts.append(f'<rect x="330" y="{y}" width="{520*bill/maxbill:.1f}" height="34" fill="#2e86ab"/><text x="{345+520*bill/maxbill:.1f}" y="{y+25}" font-size="21">£{bill:,.0f}/yr</text>')
        parts.append(f'<rect x="330" y="{y+42}" width="{520*carbon/maxco2:.1f}" height="34" fill="#53a06b"/><text x="{345+520*carbon/maxco2:.1f}" y="{y+67}" font-size="21">{carbon:,.0f} kgCO₂e/yr</text>')
    parts.append('<text x="60" y="725" font-size="20">Blue = bill including standing charges/maintenance · Green = operational CO₂e</text></g></svg>')
    (ROOT/"assets"/"default_scenario_results.svg").write_text("\n".join(parts))
    # PNG via Pillow
    from PIL import Image, ImageDraw, ImageFont
    img=Image.new("RGB",(1800,1000),"white"); d=ImageDraw.Draw(img)
    try:
        title=ImageFont.truetype("DejaVuSans-Bold.ttf",46); font=ImageFont.truetype("DejaVuSans.ttf",30); bold=ImageFont.truetype("DejaVuSans-Bold.ttf",30)
    except Exception:
        title=font=bold=ImageFont.load_default()
    d.text((70,55),"Default scenario: annual bill and operational CO2e",fill="#17324a",font=title)
    d.text((70,120),"95 m2 Crewe/North-West semi - screening assumptions",fill="#17324a",font=font)
    for i,(label,bill,carbon) in enumerate(zip(labels,bills,co2)):
        y=190+i*145; d.text((70,y+28),label,fill="#17324a",font=bold)
        bw=650*bill/maxbill; d.rectangle([470,y,470+bw,y+42],fill="#2e86ab"); d.text((485+bw,y+5),f"£{bill:,.0f}/yr",fill="#17324a",font=font)
        cw=650*carbon/maxco2; d.rectangle([470,y+55,470+cw,y+97],fill="#53a06b"); d.text((485+cw,y+60),f"{carbon:,.0f} kgCO2e/yr",fill="#17324a",font=font)
    img.save(ROOT/"assets"/"default_scenario_results_hd.png")
    print("Generated assets/default_scenario_results.svg and .png")
if __name__=="__main__": main()
