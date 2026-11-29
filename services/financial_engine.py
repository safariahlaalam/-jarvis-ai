"""Deterministic Python Financial Engine & Iraqi/Global Sector Solution Playbooks."""
import re
from typing import Any

_METRIC_ALIASES: dict[str, list[str]] = {
    "revenue": [
        "revenue", "total_revenue", "sales", "total_sales", "turnover",
        "الإيرادات", "إجمالي الإيرادات", "المبيعات", "إجمالي المبيعات",
    ],
    "cogs": [
        "cogs", "cost_of_goods_sold", "cost_of_sales", "purchases",
        "تكلفة البضاعة المباعة", "تكلفة المبيعات", "تكلفة المشتريات", "المشتريات",
    ],
    "opex": [
        "opex", "operating_expenses", "overhead", "expenses", "total_expenses",
        "المصاريف التشغيلية", "المصروفات التشغيلية", "المصاريف", "المصروفات",
    ],
    "fixed_costs": [
        "fixed_costs", "fixed_cost", "rent_and_salaries",
        "التكاليف الثابتة", "المصاريف الثابتة",
    ],
    "cash": [
        "cash", "cash_balance", "cash_and_equivalents",
        "النقدية", "السيولة النقدية", "الرصيد النقدي",
    ],
    "current_assets": [
        "current_assets", "الأصول المتداولة",
    ],
    "current_liabilities": [
        "current_liabilities", "الالتزامات المتداولة", "الخصوم المتداولة",
    ],
    "inventory": [
        "inventory", "stock", "المخزون", "قيمة المخزون",
    ],
    "accounts_receivable": [
        "accounts_receivable", "receivables", "الذمم المدينة", "العملاء", "الديون على العملاء",
    ],
    "total_debt": [
        "total_debt", "debt", "total_liabilities", "إجمالي الديون", "الديون",
    ],
    "total_equity": [
        "total_equity", "equity", "shareholders_equity", "حقوق الملكية",
    ],
}

IRAQ_SECTOR_PLAYBOOKS: dict[str, dict[str, Any]] = {
    "pharmacy": {
        "sector_code": "pharmacy",
        "sector_name_ar": "الصيدليات والمذاخر الطبية",
        "sector_name_en": "Pharmacies & Medical Warehouses",
        "local_iraq_dynamics": [
            "الالتزام بالتسعيرة الدوائية الرسمية وضبط هوامش الربح بين الأدوية المسعّرة والأصناف الحرة.",
            "إدارة عروض البونص (Bonus) والخصومات النقدية من المذاخر وشركات التوزيع المحلية.",
            "مراقبة تواريخ الصلاحية (Near-Expiry) للأدوية قبل 6 أشهر لتجنب شطبها كخسارة صافية.",
            "توسيع قسم مستحضرات العناية بالبشرة (Dermocosmetics) والمكملات الغذائية لرفع متوسط هامش الفاتورة.",
        ],
        "global_benchmarks": [
            "نموذج صيدليات CVS وBoots في تحويل الصيدلية إلى مركز رعاية صحية وتجميل متكامل (Front-of-Store Margin Mix).",
            "تطبيق نظام ABC Inventory Classification لتجميد رأس المال فقط في الأصناف سريعة الدوران.",
        ],
        "core_kpis": ["Gross Margin % (Target 24-32%)", "Expired Stock % (<1.5%)", "Cosmetics/OTC Share of Sales (>35%)"],
    },
    "restaurant": {
        "sector_code": "restaurant",
        "sector_name_ar": "المطاعم والكافيهات والوجبات السريعة",
        "sector_name_en": "Restaurants, Cafes & QSR",
        "local_iraq_dynamics": [
            "ضبط تكلفة المواد الأولية (Food Cost) في ظل تقلبات أسعار اللحوم والزيوت والمستوردات في السوق العراقي.",
            "تحسين صافي الهامش مع تطبيقات التوصيل المحلية (مثل طلبات وتوترز) عبر تسعير ذكي لقوائم التوصيل وعروض الوجبات المزدوجة.",
            "هندسة قائمة الطعام (Menu Engineering) لإبراز الأطباق عالية الربحية وتقليص الأصناف بطيئة الحركة.",
            "تقليل هدر المطبخ (Kitchen Waste) ومطابقة الجرد اليومي للمواد الخام مع المبيعات الفعلية.",
        ],
        "global_benchmarks": [
            "قاعدة Prime Cost العالمية (Food Cost + Labor Cost <= 60% من الإيرادات).",
            "استراتيجية Cross-Utilization لاستخدام نفس المكونات الطازجة في أكثر من طبق لتقليل التلف.",
        ],
        "core_kpis": ["Food Cost % (Target 28-34%)", "Prime Cost % (<60%)", "Delivery App Net Margin %"],
    },
    "supermarket": {
        "sector_code": "supermarket",
        "sector_name_ar": "الأسواق المركزية والسوبرماركت والمواد الغذائية",
        "sector_name_en": "Supermarkets & FMCG Retail",
        "local_iraq_dynamics": [
            "تسريع دوران المخزون (Inventory Turnover) للمواد الغذائية سريعة الحركة والاستفادة من خصومات الجملة في أسواق الجملة المحلية (مثل جميلة والشورجة).",
            "تخصيص مساحات العرض الذهبية (End-Caps) للأصناف ذات الهامش المرتفع بدلاً من الاكتفاء بالسلع الأساسية منخفضة الربح.",
            "ضبط التوالف والسرقات (Shrinkage) في الألبان واللحوم والخضروات بنظام جرد أسبوعي.",
            "تشجيع الدفع الإلكتروني (زين كاش / كي كارد) وتصميم بطاقات ولاء لرفع تكرار الزيارة.",
        ],
        "global_benchmarks": [
            "نموذج Aldi وCarrefour في تحليل سلة المشتريات (Market Basket Analysis) لربط السلع الأساسية بالسلع التكميلية.",
            "إدارة الموردين عبر عقود استرجاع البضاعة قريبة الانتهاء أو خصومات الرفوف (Slotting Fees).",
        ],
        "core_kpis": ["Inventory Turnover Days (<25 days)", "Shrinkage % (<1.2%)", "Average Basket Size"],
    },
    "ecommerce": {
        "sector_code": "ecommerce",
        "sector_name_ar": "التجارة الإلكترونية ومتاجر الملابس والكوزمتك",
        "sector_name_en": "E-Commerce, Fashion & Cosmetics Social Commerce",
        "local_iraq_dynamics": [
            "معالجة مشكلة الطلبات الراجعة (RTO - Return to Origin) مع شركات التوصيل في بغداد والمحافظات عبر تأكيد الطلبات ورسوم شحن ذكية.",
            "خفض تكلفة الاستحواذ على العميل (CAC) في إعلانات إنستغرام وتيك توك عبر المحتوى القصير والعروض المجمعة (Bundles).",
            "تسييل البضاعة الموسمية الراكدة قبل انتهاء الموسم لتفادي تجميد السيولة النقدية.",
            "تحفيز الدفع المسبق الإلكتروني لتقليل نسبة رفض الاستلام عند الباب.",
        ],
        "global_benchmarks": [
            "نموذج Shein وZara في التوريد الرشيق (Small Batch Testing) قبل طلب كميات كبيرة من أي موديل.",
            "التركيز على القيمة الدائمة للعميل (LTV) عبر إعادة استهداف العملاء السابقين بتكلفة شبه صفرية.",
        ],
        "core_kpis": ["RTO / Return Rate % (<12%)", "ROAS (Return on Ad Spend > 4x)", "Repeat Purchase Rate %"],
    },
    "medical_clinic": {
        "sector_code": "medical_clinic",
        "sector_name_ar": "المجمعات الطبية والعيادات التخصصية والمختبرات",
        "sector_name_en": "Medical Complexes, Clinics & Diagnostic Labs",
        "local_iraq_dynamics": [
            "رفع نسبة إشغال غرف العيادات والأجهزة التشخيصية (السونار، المختبر، الأسنان، الليزر) خارج ساعات الذروة المسائية.",
            "ضبط تكلفة المواد المستهلكة الطبية (Consumables) ومحاليل المختبر وربطها بعدد الفحوصات الفعلية.",
            "تقليل نسبة المواعيد الفائتة (No-Shows) عبر التذكير الآلي قبل الموعد بـ 24 ساعة.",
            "تصميم باقات فحوصات شاملة وبرامج متابعة مزمنة لزيادة العائد لكل مراجع.",
        ],
        "global_benchmarks": [
            "نماذج التشغيل الطبي الحديثة في جدولة المرضى المزدوجة الذكية (Wave Scheduling) وتكامل المختبر مع العيادات.",
        ],
        "core_kpis": ["Chair/Room Utilization % (>75%)", "Consumables Cost %", "Patient Retention & Follow-up %"],
    },
    "construction_retail": {
        "sector_code": "construction_retail",
        "sector_name_ar": "تجارة المواد الإنشائية والكهربائيات والأثاث",
        "sector_name_en": "Construction Materials, Appliances & Furniture",
        "local_iraq_dynamics": [
            "ضبط البيع بالآجل وتحديد سقف ائتماني صارم للعملاء والمقاولين لمنع أزمة السيولة (Working Capital Trap).",
            "التحوط من تذبذب أسعار الاستيراد والشحن عبر تسعير مرن ومراجعة دورية لتكلفة الاستبدال.",
            "ربط بيع الأجهزة الكهربائية والمواد الإنشائية بعقود صيانة وتركيب وخدمات ما بعد البيع لرفع الهامش الصافي.",
            "تصفية الموديلات والقطع بطيئة الحركة بعروض المقاولين والمشاريع.",
        ],
        "global_benchmarks": [
            "نموذج Home Depot في تقسيم العملاء بين أفراد (B2C) ومقاولين محترفين (Pro B2B) بشروط دفع وحوافز مستقلة.",
        ],
        "core_kpis": ["Days Sales Outstanding / DSO (<45 days)", "Gross Margin per Category", "Dead Stock Ratio %"],
    },
    "education": {
        "sector_code": "education",
        "sector_name_ar": "المدارس الأهلية ومراكز التدريب والأكاديميات",
        "sector_name_en": "Private Schools, Academies & Training Centers",
        "local_iraq_dynamics": [
            "موازنة التدفقات النقدية لتغطية رواتب الكادر والمصاريف الثابتة خلال أشهر العطلة الصيفية.",
            "إدارة تحصيل الأقساط الدراسية بجدولة إلكترونية وتنبيهات مبكرة لتقليل الديون المتأخرة.",
            "استغلال القاعات والمختبرات في الفترة المسائية والعطلة الصيفية بدورات تقوية ولغات وبرمجة.",
            "تحسين نسبة الطلاب إلى المعلمين لضمان جودة التعليم دون تضخم بند الرواتب.",
        ],
        "global_benchmarks": [
            "نماذج المجموعات التعليمية الدولية في تنويع الإيرادات غير الدراسية (النقل، الأنشطة، الدورات الصيفية).",
        ],
        "core_kpis": ["Classroom Occupancy % (>85%)", "Tuition Collection Rate % (>95%)", "Faculty Payroll to Revenue %"],
    },
    "general": {
        "sector_code": "general",
        "sector_name_ar": "نشاط تجاري وخدمي عام (السوق العراقي)",
        "sector_name_en": "General Commercial & Service Enterprise (Iraq Market)",
        "local_iraq_dynamics": [
            "حماية هوامش الربح من تقلبات تكاليف الاستيراد والشحن وسعر الصرف في السوق المحلي.",
            "دمج حلول الدفع الإلكتروني (زين كاش، كي كارد، سوبر كي) لتسريع التحصيل وتقليل مخاطر النقد.",
            "فصل المصاريف الشخصية للمالك عن حسابات الشركة وتحديد راتب إداري ثابت.",
            "التركيز على المنتجات والخدمات الأعلى ربحية وتقليص المصاريف الإدارية غير المنتجة.",
        ],
        "global_benchmarks": [
            "تطبيق مبدأ Pareto 80/20 لتحليل أكثر 20% من العملاء والمنتجات تحقيقاً لصافي الربح.",
            "بناء احتياطي سيولة نقدية يغطي 3 إلى 6 أشهر من المصاريف التشغيلية الثابتة.",
        ],
        "core_kpis": ["Net Operating Margin %", "Cash Runway (Months)", "Working Capital Ratio"],
    },
}


def get_sector_playbook(industry_hint: str | None) -> dict[str, Any]:
    """Match a company's industry string (Arabic or English) to its Iraqi & Global Playbook."""
    raw = (industry_hint or "").strip().lower()
    if any(k in raw for k in ("pharm", "صيدل", "دواء", "أدوية", "مذخر", "طبي")):
        return IRAQ_SECTOR_PLAYBOOKS["pharmacy"]
    if any(k in raw for k in ("rest", "cafe", "food", "مطعم", "مطاعم", "كافيه", "مقهى", "وجبات")):
        return IRAQ_SECTOR_PLAYBOOKS["restaurant"]
    if any(k in raw for k in ("super", "market", "grocery", "سوبر", "ماركت", "غذائ", "أسواق")):
        return IRAQ_SECTOR_PLAYBOOKS["supermarket"]
    if any(k in raw for k in ("ecom", "online", "fashion", "clothes", "إلكترون", "ملابس", "كوزمتك", "متجر")):
        return IRAQ_SECTOR_PLAYBOOKS["ecommerce"]
    if any(k in raw for k in ("clinic", "hospital", "lab", "عياد", "مجمع", "مختبر", "أسنان")):
        return IRAQ_SECTOR_PLAYBOOKS["medical_clinic"]
    if any(k in raw for k in ("const", "build", "electr", "furn", "إنشائ", "بناء", "كهربائ", "أثاث")):
        return IRAQ_SECTOR_PLAYBOOKS["construction_retail"]
    if any(k in raw for k in ("school", "acad", "train", "educ", "مدرس", "مدارس", "أكاديم", "تدريب", "معهد")):
        return IRAQ_SECTOR_PLAYBOOKS["education"]
    return IRAQ_SECTOR_PLAYBOOKS["general"]


def _extract_from_text(text: str) -> dict[str, float]:
    found: dict[str, float] = {}
    for canonical, aliases in _METRIC_ALIASES.items():
        for alias in aliases:
            escaped = re.escape(alias).replace(r"\ ", r"\s+")
            pattern = rf"(?:{escaped})\s*[:=\-]\s*\$?\s*([0-9][0-9,\.]*)"
            match = re.search(pattern, text, flags=re.IGNORECASE)
            if match:
                try:
                    found[canonical] = float(match.group(1).replace(",", ""))
                    break
                except ValueError:
                    continue
    return found


def _extract_from_manifests(manifests: list[dict[str, Any]]) -> dict[str, float]:
    aggregated: dict[str, float] = {}
    for m in manifests:
        col_totals = m.get("numeric_column_totals") or {}
        if not isinstance(col_totals, dict):
            continue
        for raw_col, val in col_totals.items():
            if not isinstance(val, (int, float)):
                continue
            norm_col = str(raw_col).strip().lower().replace(" ", "_")
            for canonical, aliases in _METRIC_ALIASES.items():
                norm_aliases = {a.lower().replace(" ", "_") for a in aliases}
                if norm_col in norm_aliases or any(
                    a in norm_col for a in norm_aliases if len(a) >= 4
                ):
                    aggregated[canonical] = round(
                        aggregated.get(canonical, 0.0) + float(val), 2
                    )
                    break
    return aggregated


def run_financial_analysis(
    prompt_text: str = "",
    manifests: list[dict[str, Any]] | None = None,
    previous_reports: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Execute deterministic financial ratios, forecasts, stress tests, and MoM comparisons.
    Zero LLM guesswork: pure Python arithmetic.
    """
    manifest_inputs = _extract_from_manifests(manifests or [])
    text_inputs = _extract_from_text(prompt_text)
    inputs: dict[str, float] = {**manifest_inputs, **text_inputs}

    missing_core_fields = [
        field
        for field in (
            "revenue",
            "cogs",
            "opex",
            "cash",
            "current_assets",
            "current_liabilities",
        )
        if field not in inputs
    ]

    if not inputs:
        return {
            "status": "insufficient_numeric_data",
            "extracted_inputs": {},
            "missing_core_fields": missing_core_fields,
            "ratios": {},
            "projections": {},
            "stress_tests": {},
            "period_comparison": {},
        }

    rev = inputs.get("revenue")
    cogs = inputs.get("cogs")
    opex = inputs.get("opex")
    fixed_costs = inputs.get("fixed_costs")
    cash = inputs.get("cash")
    curr_assets = inputs.get("current_assets")
    curr_liab = inputs.get("current_liabilities")
    inventory = inputs.get("inventory", 0.0)
    receivables = inputs.get("accounts_receivable")
    debt = inputs.get("total_debt")
    equity = inputs.get("total_equity")

    ratios: dict[str, Any] = {}

    # 1. Profitability & Margins
    gross_profit: float | None = None
    if rev is not None and cogs is not None:
        gross_profit = round(rev - cogs, 2)
        ratios["gross_profit"] = gross_profit
        if rev > 0:
            ratios["gross_margin_pct"] = round((gross_profit / rev) * 100, 2)
            ratios["cogs_to_revenue_pct"] = round((cogs / rev) * 100, 2)

    operating_profit: float | None = None
    if gross_profit is not None and opex is not None:
        operating_profit = round(gross_profit - opex, 2)
        ratios["operating_profit_ebit"] = operating_profit
        if rev and rev > 0:
            ratios["operating_margin_pct"] = round((operating_profit / rev) * 100, 2)
            ratios["opex_to_revenue_pct"] = round((opex / rev) * 100, 2)
    elif rev is not None and opex is not None and cogs is None:
        operating_profit = round(rev - opex, 2)
        ratios["net_operating_surplus"] = operating_profit
        if rev > 0:
            ratios["operating_margin_pct"] = round((operating_profit / rev) * 100, 2)

    # 2. Liquidity, Receivables & Working Capital
    if curr_assets is not None and curr_liab is not None:
        ratios["working_capital"] = round(curr_assets - curr_liab, 2)
        if curr_liab > 0:
            ratios["current_ratio"] = round(curr_assets / curr_liab, 2)
            ratios["quick_ratio"] = round((curr_assets - inventory) / curr_liab, 2)

    if cash is not None and opex is not None and opex > 0:
        ratios["cash_runway_months"] = round(cash / opex, 2)

    if receivables is not None and rev is not None and rev > 0:
        ratios["receivables_to_revenue_pct"] = round((receivables / rev) * 100, 2)

    # 3. Leverage / Debt
    if debt is not None and equity is not None and equity > 0:
        ratios["debt_to_equity_ratio"] = round(debt / equity, 2)

    # 4. Break-even Analysis
    if fixed_costs is not None and rev is not None and cogs is not None and rev > 0:
        cm_ratio = (rev - cogs) / rev
        if cm_ratio > 0:
            be_rev = round(fixed_costs / cm_ratio, 2)
            ratios["contribution_margin_pct"] = round(cm_ratio * 100, 2)
            ratios["break_even_revenue"] = be_rev
            ratios["margin_of_safety_pct"] = round(((rev - be_rev) / rev) * 100, 2)

    # 5. Deterministic Baseline Forecasts (3, 6, 12 Months)
    projections: dict[str, Any] = {}
    if rev is not None:
        base_profit = operating_profit if operating_profit is not None else (gross_profit or 0.0)
        profit_ratio = (base_profit / rev) if rev > 0 else 0.0
        for months, growth_rate in ((3, 0.03), (6, 0.05), (12, 0.08)):
            proj_rev = round(rev * months * (1 + growth_rate), 2)
            proj_profit = round(proj_rev * profit_ratio, 2)
            projections[f"{months}_months_baseline"] = {
                "assumed_growth_pct": round(growth_rate * 100, 1),
                "projected_cumulative_revenue": proj_rev,
                "projected_cumulative_operating_profit": proj_profit,
            }

    # 6. Mandatory Stress Tests (Revenue Shock, COGS Surge, Import/FX Cost Shock)
    stress_tests: dict[str, Any] = {}
    if rev is not None:
        shocked_rev = round(rev * 0.80, 2)
        st1: dict[str, Any] = {"revenue_after_20pct_drop": shocked_rev}
        if cogs is not None:
            scaled_cogs = round(cogs * 0.80, 2)
            gp1 = round(shocked_rev - scaled_cogs, 2)
            st1["gross_profit"] = gp1
            if opex is not None:
                st1["operating_profit"] = round(gp1 - opex, 2)
        elif opex is not None:
            st1["operating_profit"] = round(shocked_rev - opex, 2)
        stress_tests["stress_1_sales_drop_20pct"] = st1

    if rev is not None and cogs is not None:
        shocked_cogs = round(cogs * 1.15, 2)
        gp2 = round(rev - shocked_cogs, 2)
        st2: dict[str, Any] = {
            "cogs_after_15pct_surge": shocked_cogs,
            "gross_profit": gp2,
            "gross_margin_pct": round((gp2 / rev) * 100, 2) if rev > 0 else 0.0,
        }
        if opex is not None:
            st2["operating_profit"] = round(gp2 - opex, 2)
        stress_tests["stress_2_cogs_surge_15pct"] = st2

        # Scenario 3: +10% Import / Exchange Rate Cost Shock
        fx_cogs = round(cogs * 1.10, 2)
        gp3 = round(rev - fx_cogs, 2)
        stress_tests["stress_3_fx_import_cost_plus_10pct"] = {
            "cogs_after_10pct_fx_shock": fx_cogs,
            "gross_profit": gp3,
            "operating_profit": round(gp3 - opex, 2) if opex is not None else None,
        }

    # 7. Historical Month-over-Month Comparison (Persistent Memory)
    period_comparison: dict[str, Any] = {}
    if previous_reports:
        last_rep = previous_reports[0]
        prev_metrics = (last_rep.get("computed_metrics") or {}).get("extracted_inputs") or {}
        if prev_metrics:
            deltas: dict[str, Any] = {}
            for k in ("revenue", "cogs", "opex", "cash"):
                if k in inputs and k in prev_metrics and prev_metrics[k] != 0:
                    diff = round(inputs[k] - float(prev_metrics[k]), 2)
                    pct = round((diff / float(prev_metrics[k])) * 100, 2)
                    deltas[k] = {
                        "previous": prev_metrics[k],
                        "current": inputs[k],
                        "delta": diff,
                        "change_pct": pct,
                    }
            if deltas:
                period_comparison = {
                    "compared_against_report": last_rep.get("report_title", "Previous Snapshot"),
                    "compared_at": str(last_rep.get("created_at", "")),
                    "changes": deltas,
                }

    return {
        "status": "computed",
        "extracted_inputs": inputs,
        "missing_core_fields": missing_core_fields,
        "ratios": ratios,
        "projections": projections,
        "stress_tests": stress_tests,
        "period_comparison": period_comparison,
    }
