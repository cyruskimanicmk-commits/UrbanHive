"""
Kenya Location Dimensions and Cost Code Catalog

Provides standardized dimensions for financial reporting:
- Counties
- Localities (sub-counties/constituencies)
- Cost codes for land development
"""

from decimal import Decimal
from typing import Dict, List, Any


# ============================================================================
# KENYA COUNTIES
# ============================================================================

KENYA_COUNTIES: List[Dict[str, Any]] = [
    # Major counties with land development activity
    {"code": "001", "name": "Mombasa", "region": "Coast"},
    {"code": "002", "name": "Kwale", "region": "Coast"},
    {"code": "003", "name": "Kilifi", "region": "Coast"},
    {"code": "004", "name": "Tana River", "region": "Coast"},
    {"code": "005", "name": "Lamu", "region": "Coast"},
    {"code": "006", "name": "Taita Taveta", "region": "Coast"},
    {"code": "007", "name": "Garissa", "region": "North Eastern"},
    {"code": "008", "name": "Wajir", "region": "North Eastern"},
    {"code": "009", "name": "Mandera", "region": "North Eastern"},
    {"code": "010", "name": "Marsabit", "region": "Eastern"},
    {"code": "011", "name": "Isiolo", "region": "Eastern"},
    {"code": "012", "name": "Meru", "region": "Eastern"},
    {"code": "013", "name": "Tharaka-Nithi", "region": "Eastern"},
    {"code": "014", "name": "Embu", "region": "Eastern"},
    {"code": "015", "name": "Kitui", "region": "Eastern"},
    {"code": "016", "name": "Machakos", "region": "Eastern"},
    {"code": "017", "name": "Makueni", "region": "Eastern"},
    {"code": "018", "name": "Nyandarua", "region": "Central"},
    {"code": "019", "name": "Nyeri", "region": "Central"},
    {"code": "020", "name": "Kirinyaga", "region": "Central"},
    {"code": "021", "name": "Murang'a", "region": "Central"},
    {"code": "022", "name": "Kiambu", "region": "Central"},
    {"code": "023", "name": "Turkana", "region": "Rift Valley"},
    {"code": "024", "name": "West Pokot", "region": "Rift Valley"},
    {"code": "025", "name": "Samburu", "region": "Rift Valley"},
    {"code": "026", "name": "Trans Nzoia", "region": "Rift Valley"},
    {"code": "027", "name": "Uasin Gishu", "region": "Rift Valley"},
    {"code": "028", "name": "Elgeyo Marakwet", "region": "Rift Valley"},
    {"code": "029", "name": "Nandi", "region": "Rift Valley"},
    {"code": "030", "name": "Baringo", "region": "Rift Valley"},
    {"code": "031", "name": "Laikipia", "region": "Rift Valley"},
    {"code": "032", "name": "Nakuru", "region": "Rift Valley"},
    {"code": "033", "name": "Narok", "region": "Rift Valley"},
    {"code": "034", "name": "Kajiado", "region": "Rift Valley"},
    {"code": "035", "name": "Kericho", "region": "Rift Valley"},
    {"code": "036", "name": "Bomet", "region": "Rift Valley"},
    {"code": "037", "name": "Kakamega", "region": "Western"},
    {"code": "038", "name": "Vihiga", "region": "Western"},
    {"code": "039", "name": "Bungoma", "region": "Western"},
    {"code": "040", "name": "Busia", "region": "Western"},
    {"code": "041", "name": "Siaya", "region": "Nyanza"},
    {"code": "042", "name": "Kisumu", "region": "Nyanza"},
    {"code": "043", "name": "Homa Bay", "region": "Nyanza"},
    {"code": "044", "name": "Migori", "region": "Nyanza"},
    {"code": "045", "name": "Kisii", "region": "Nyanza"},
    {"code": "046", "name": "Nyamira", "region": "Nyanza"},
    {"code": "047", "name": "Nairobi", "region": "Nairobi"},
]

# High-activity counties for land development
HIGH_ACTIVITY_COUNTIES = [
    "Nairobi", "Kiambu", "Machakos", "Kajiado", "Nakuru",
    "Mombasa", "Kilifi", "Kisumu", "Uasin Gishu", "Nyeri"
]


# ============================================================================
# LOCALITIES (SUB-COUNTIES) - SAMPLE FOR HIGH-ACTIVITY COUNTIES
# ============================================================================

KENYA_LOCALITIES: Dict[str, List[Dict[str, str]]] = {
    "Nairobi": [
        {"code": "047-001", "name": "Westlands"},
        {"code": "047-002", "name": "Dagoretti North"},
        {"code": "047-003", "name": "Dagoretti South"},
        {"code": "047-004", "name": "Langata"},
        {"code": "047-005", "name": "Kibra"},
        {"code": "047-006", "name": "Roysambu"},
        {"code": "047-007", "name": "Kasarani"},
        {"code": "047-008", "name": "Ruaraka"},
        {"code": "047-009", "name": "Embakasi South"},
        {"code": "047-010", "name": "Embakasi North"},
        {"code": "047-011", "name": "Embakasi Central"},
        {"code": "047-012", "name": "Embakasi East"},
        {"code": "047-013", "name": "Embakasi West"},
        {"code": "047-014", "name": "Makadara"},
        {"code": "047-015", "name": "Kamukunji"},
        {"code": "047-016", "name": "Starehe"},
        {"code": "047-017", "name": "Mathare"},
    ],
    "Kiambu": [
        {"code": "022-001", "name": "Gatundu South"},
        {"code": "022-002", "name": "Gatundu North"},
        {"code": "022-003", "name": "Juja"},
        {"code": "022-004", "name": "Thika Town"},
        {"code": "022-005", "name": "Ruiru"},
        {"code": "022-006", "name": "Githunguri"},
        {"code": "022-007", "name": "Kiambu"},
        {"code": "022-008", "name": "Kiambaa"},
        {"code": "022-009", "name": "Kabete"},
        {"code": "022-010", "name": "Kikuyu"},
        {"code": "022-011", "name": "Limuru"},
        {"code": "022-012", "name": "Lari"},
    ],
    "Machakos": [
        {"code": "016-001", "name": "Masinga"},
        {"code": "016-002", "name": "Yatta"},
        {"code": "016-003", "name": "Kangundo"},
        {"code": "016-004", "name": "Matungulu"},
        {"code": "016-005", "name": "Kathiani"},
        {"code": "016-006", "name": "Mavoko"},
        {"code": "016-007", "name": "Machakos Town"},
        {"code": "016-008", "name": "Mwala"},
    ],
    "Kajiado": [
        {"code": "034-001", "name": "Kajiado North"},
        {"code": "034-002", "name": "Kajiado Central"},
        {"code": "034-003", "name": "Kajiado East"},
        {"code": "034-004", "name": "Kajiado West"},
        {"code": "034-005", "name": "Kajiado South"},
    ],
    "Nakuru": [
        {"code": "032-001", "name": "Molo"},
        {"code": "032-002", "name": "Njoro"},
        {"code": "032-003", "name": "Naivasha"},
        {"code": "032-004", "name": "Gilgil"},
        {"code": "032-005", "name": "Kuresoi South"},
        {"code": "032-006", "name": "Kuresoi North"},
        {"code": "032-007", "name": "Subukia"},
        {"code": "032-008", "name": "Rongai"},
        {"code": "032-009", "name": "Bahati"},
        {"code": "032-010", "name": "Nakuru Town West"},
        {"code": "032-011", "name": "Nakuru Town East"},
    ],
}


# ============================================================================
# COST CODE CATALOG
# ============================================================================

COST_CODE_CATALOG: List[Dict[str, Any]] = [
    # Land Acquisition
    {
        "code": "LA-100",
        "name": "Land Purchase",
        "category": "land_acquisition",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "LA-110",
        "name": "Stamp Duty on Purchase",
        "category": "land_acquisition",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "LA-120",
        "name": "Legal Fees - Acquisition",
        "category": "land_acquisition",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "LA-130",
        "name": "Valuation Fees",
        "category": "land_acquisition",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    
    # Survey & Planning
    {
        "code": "SP-200",
        "name": "Cadastral Survey",
        "category": "survey",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "SP-210",
        "name": "Topographical Survey",
        "category": "survey",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "SP-220",
        "name": "Subdivision Planning",
        "category": "survey",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "SP-230",
        "name": "Environmental Impact Assessment",
        "category": "survey",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "SP-240",
        "name": "Physical Planning Approval",
        "category": "survey",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    
    # Legal & Compliance
    {
        "code": "LC-300",
        "name": "Title Search",
        "category": "legal",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "LC-310",
        "name": "Title Processing",
        "category": "legal",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "LC-320",
        "name": "Land Control Board Consent",
        "category": "legal",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "LC-330",
        "name": "Rates Clearance",
        "category": "legal",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    
    # Infrastructure Development
    {
        "code": "ID-400",
        "name": "Road Construction",
        "category": "infrastructure",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "ID-410",
        "name": "Water Reticulation",
        "category": "infrastructure",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "ID-420",
        "name": "Electricity Installation",
        "category": "infrastructure",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "ID-430",
        "name": "Drainage System",
        "category": "infrastructure",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "ID-440",
        "name": "Fencing - Perimeter",
        "category": "infrastructure",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "ID-450",
        "name": "Fencing - Individual Plots",
        "category": "infrastructure",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "ID-460",
        "name": "Gate & Security Post",
        "category": "infrastructure",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    
    # Marketing & Sales (Partially Capitalizable)
    {
        "code": "MK-500",
        "name": "Signage & Billboards",
        "category": "marketing",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("50.00"),  # 50% capitalizable
    },
    {
        "code": "MK-510",
        "name": "Show House Construction",
        "category": "marketing",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "MK-520",
        "name": "Site Office",
        "category": "marketing",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),
    },
    {
        "code": "MK-530",
        "name": "Digital Marketing",
        "category": "marketing",
        "is_capitalizable": False,
        "capitalize_percentage": Decimal("0.00"),
    },
    {
        "code": "MK-540",
        "name": "Print Media",
        "category": "marketing",
        "is_capitalizable": False,
        "capitalize_percentage": Decimal("0.00"),
    },
    {
        "code": "MK-550",
        "name": "Sales Events",
        "category": "marketing",
        "is_capitalizable": False,
        "capitalize_percentage": Decimal("0.00"),
    },
    
    # Administration (Not Capitalizable)
    {
        "code": "AD-600",
        "name": "Project Management",
        "category": "administration",
        "is_capitalizable": False,
        "capitalize_percentage": Decimal("0.00"),
    },
    {
        "code": "AD-610",
        "name": "Site Security",
        "category": "administration",
        "is_capitalizable": False,
        "capitalize_percentage": Decimal("0.00"),
    },
    {
        "code": "AD-620",
        "name": "Insurance",
        "category": "administration",
        "is_capitalizable": False,
        "capitalize_percentage": Decimal("0.00"),
    },
    
    # Finance Costs
    {
        "code": "FC-700",
        "name": "Interest - Project Finance",
        "category": "finance",
        "is_capitalizable": True,
        "capitalize_percentage": Decimal("100.00"),  # Capitalizable during development
    },
    {
        "code": "FC-710",
        "name": "Bank Charges",
        "category": "finance",
        "is_capitalizable": False,
        "capitalize_percentage": Decimal("0.00"),
    },
]


# ============================================================================
# TAX RATES (Kenya)
# ============================================================================

KENYA_TAX_RATES = {
    # VAT
    "vat_standard": Decimal("0.16"),  # 16%
    "vat_exempt": Decimal("0.00"),     # Exempt
    
    # Stamp Duty on Land
    "stamp_duty_urban": Decimal("0.04"),   # 4% (urban areas)
    "stamp_duty_rural": Decimal("0.02"),   # 2% (rural areas)
    
    # Withholding Tax
    "wht_professional_resident": Decimal("0.05"),     # 5%
    "wht_professional_non_resident": Decimal("0.20"),  # 20%
    "wht_contractor": Decimal("0.03"),                  # 3%
    "wht_rent_commercial": Decimal("0.10"),            # 10%
    
    # Capital Gains Tax
    "cgt_rate": Decimal("0.15"),  # 15%
    
    # PAYE bands (monthly)
    "paye_bands": [
        {"min": 0, "max": 24000, "rate": Decimal("0.10")},
        {"min": 24001, "max": 32333, "rate": Decimal("0.25")},
        {"min": 32334, "max": 500000, "rate": Decimal("0.30")},
        {"min": 500001, "max": 800000, "rate": Decimal("0.325")},
        {"min": 800001, "max": float('inf'), "rate": Decimal("0.35")},
    ],
    
    # NHIF bands (monthly)
    "nhif_bands": [
        {"min": 0, "max": 5999, "contribution": Decimal("150")},
        {"min": 6000, "max": 7999, "contribution": Decimal("300")},
        {"min": 8000, "max": 11999, "contribution": Decimal("400")},
        {"min": 12000, "max": 14999, "contribution": Decimal("500")},
        {"min": 15000, "max": 19999, "contribution": Decimal("600")},
        {"min": 20000, "max": 24999, "contribution": Decimal("750")},
        {"min": 25000, "max": 29999, "contribution": Decimal("850")},
        {"min": 30000, "max": 34999, "contribution": Decimal("900")},
        {"min": 35000, "max": 39999, "contribution": Decimal("950")},
        {"min": 40000, "max": 44999, "contribution": Decimal("1000")},
        {"min": 45000, "max": 49999, "contribution": Decimal("1100")},
        {"min": 50000, "max": 59999, "contribution": Decimal("1200")},
        {"min": 60000, "max": 69999, "contribution": Decimal("1300")},
        {"min": 70000, "max": 79999, "contribution": Decimal("1400")},
        {"min": 80000, "max": 89999, "contribution": Decimal("1500")},
        {"min": 90000, "max": 99999, "contribution": Decimal("1600")},
        {"min": 100000, "max": float('inf'), "contribution": Decimal("1700")},
    ],
    
    # NSSF (Tier I and II)
    "nssf_tier1_limit": Decimal("7000"),
    "nssf_tier2_limit": Decimal("36000"),
    "nssf_rate": Decimal("0.06"),  # 6% each (employee and employer)
    
    # Housing Levy
    "housing_levy_rate": Decimal("0.015"),  # 1.5% each (employee and employer)
}


def get_stamp_duty_rate(county: str) -> Decimal:
    """Get stamp duty rate based on county (urban vs rural)."""
    urban_counties = ["Nairobi", "Mombasa", "Kisumu"]
    if county in urban_counties:
        return KENYA_TAX_RATES["stamp_duty_urban"]
    return KENYA_TAX_RATES["stamp_duty_rural"]


def calculate_paye(gross_monthly: Decimal) -> Decimal:
    """Calculate PAYE tax for a given gross monthly salary."""
    total_tax = Decimal("0")
    remaining = gross_monthly
    previous_max = Decimal("0")
    
    for band in KENYA_TAX_RATES["paye_bands"]:
        band_min = Decimal(str(band["min"]))
        band_max = Decimal(str(band["max"]))
        rate = band["rate"]
        
        if remaining <= 0:
            break
        
        taxable_in_band = min(remaining, band_max - previous_max)
        total_tax += taxable_in_band * rate
        remaining -= taxable_in_band
        previous_max = band_max
    
    # Personal relief (KES 2,400 per month)
    personal_relief = Decimal("2400")
    return max(total_tax - personal_relief, Decimal("0"))


def calculate_nhif(gross_monthly: Decimal) -> Decimal:
    """Calculate NHIF contribution for a given gross monthly salary."""
    for band in KENYA_TAX_RATES["nhif_bands"]:
        if band["min"] <= gross_monthly <= band["max"]:
            return band["contribution"]
    return KENYA_TAX_RATES["nhif_bands"][-1]["contribution"]


def calculate_nssf(gross_monthly: Decimal) -> tuple[Decimal, Decimal]:
    """
    Calculate NSSF contributions (employee and employer).
    Returns: (employee_contribution, employer_contribution)
    """
    tier1_limit = KENYA_TAX_RATES["nssf_tier1_limit"]
    tier2_limit = KENYA_TAX_RATES["nssf_tier2_limit"]
    rate = KENYA_TAX_RATES["nssf_rate"]
    
    # Tier I (up to 7,000)
    tier1_pensionable = min(gross_monthly, tier1_limit)
    tier1_contribution = tier1_pensionable * rate
    
    # Tier II (7,000 to 36,000)
    tier2_pensionable = min(max(gross_monthly - tier1_limit, Decimal("0")), tier2_limit - tier1_limit)
    tier2_contribution = tier2_pensionable * rate
    
    total_contribution = tier1_contribution + tier2_contribution
    
    return total_contribution, total_contribution  # Same for employee and employer


def calculate_housing_levy(gross_monthly: Decimal) -> tuple[Decimal, Decimal]:
    """
    Calculate Housing Levy contributions (employee and employer).
    Returns: (employee_contribution, employer_contribution)
    """
    rate = KENYA_TAX_RATES["housing_levy_rate"]
    contribution = gross_monthly * rate
    return contribution, contribution









