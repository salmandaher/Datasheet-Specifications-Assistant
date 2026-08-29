import math
import re
from typing import Tuple, Optional, Dict, Any

class UnitNormalizer:
    """Normalizes engineering units to standard SI units with range and condition parsing."""
    
    # Conversion multipliers to SI standard
    TORQUE_TO_NM = {
        "n·m": 1.0, "n*m": 1.0, "nm": 1.0,
        "mn·m": 0.001, "mn*m": 0.001, "mnm": 0.001,
        "kg·cm": 0.0980665, "kgf·cm": 0.0980665, "kgcm": 0.0980665,
        "oz·in": 0.00706155, "ozin": 0.00706155, "oz-in": 0.00706155,
        "lb·in": 0.112985, "lbin": 0.112985, "lb-in": 0.112985
    }

    SPEED_TO_RADS = {
        "rad/s": 1.0, "rad/sec": 1.0,
        "rpm": (2.0 * math.pi) / 60.0,
        "deg/s": math.pi / 180.0, "deg/sec": math.pi / 180.0
    }

    LENGTH_TO_M = {
        "m": 1.0, "cm": 0.01, "mm": 0.001, "um": 1e-6, "µm": 1e-6,
        "in": 0.0254, "inch": 0.0254, "inches": 0.0254, "ft": 0.3048
    }

    MASS_TO_KG = {
        "kg": 1.0, "g": 0.001, "mg": 1e-6,
        "oz": 0.0283495, "lb": 0.453592, "lbs": 0.453592
    }

    POWER_TO_W = {
        "w": 1.0, "mw": 0.001, "kw": 1000.0, "hp": 745.7
    }

    CURRENT_TO_A = {
        "a": 1.0, "ma": 0.001, "ua": 1e-6, "µa": 1e-6
    }

    VOLTAGE_TO_V = {
        "v": 1.0, "mv": 0.001, "kv": 1000.0
    }

    RESISTANCE_TO_OHM = {
        "ohm": 1.0, "Ω": 1.0, "kohm": 1000.0, "kΩ": 1000.0, "mohm": 1e6, "mΩ": 1e6
    }

    FREQUENCY_TO_HZ = {
        "hz": 1.0, "khz": 1000.0, "mhz": 1e6, "ghz": 1e9
    }

    CAPACITANCE_TO_F = {
        "f": 1.0, "uf": 1e-6, "µf": 1e-6, "nf": 1e-9, "pf": 1e-12
    }

    @staticmethod
    def normalize_spec(name: str, value_raw: str, unit_raw: str, inline_condition: Optional[str] = None) -> Dict[str, Any]:
        """Convert raw spec value & unit to standard SI unit, extracting ranges and conditions."""
        
        # 1. Clean strings & combine inline condition
        combined_text = f"{name} {value_raw} {unit_raw or ''}".strip()
        condition = inline_condition or UnitNormalizer._extract_condition(combined_text)

        unit_clean = (unit_raw or "").strip().lower()
        if not unit_clean:
            unit_clean = UnitNormalizer._infer_unit_from_text(combined_text)

        # 2. Parse min/max ranges
        val_si, min_si, max_si = UnitNormalizer._parse_numeric_range(value_raw)

        # 3. Apply unit conversion factor
        unit_si, factor = UnitNormalizer._get_si_factor(unit_clean)

        if factor is not None:
            if val_si is not None:
                val_si = round(val_si * factor, 6)
            if min_si is not None:
                min_si = round(min_si * factor, 6)
            if max_si is not None:
                max_si = round(max_si * factor, 6)
        else:
            # Handle temperature °F/K conversion
            if "°f" in unit_clean or "deg f" in unit_clean:
                unit_si = "°C"
                if val_si is not None: val_si = round((val_si - 32) * 5/9, 2)
                if min_si is not None: min_si = round((min_si - 32) * 5/9, 2)
                if max_si is not None: max_si = round((max_si - 32) * 5/9, 2)
            elif "k" == unit_clean or "kelvin" in unit_clean:
                unit_si = "°C"
                if val_si is not None: val_si = round(val_si - 273.15, 2)
                if min_si is not None: min_si = round(min_si - 273.15, 2)
                if max_si is not None: max_si = round(max_si - 273.15, 2)
            elif "°c" in unit_clean or "deg c" in unit_clean:
                unit_si = "°C"

        return {
            "name": name,
            "value_raw": value_raw,
            "unit_raw": unit_raw,
            "value_si": val_si,
            "unit_si": unit_si,
            "min_value_si": min_si,
            "max_value_si": max_si,
            "condition": condition
        }

    @staticmethod
    def _get_si_factor(unit: str) -> Tuple[Optional[str], Optional[float]]:
        u = unit.strip().lower()
        if u in UnitNormalizer.TORQUE_TO_NM:
            return "N*m", UnitNormalizer.TORQUE_TO_NM[u]
        if u in UnitNormalizer.SPEED_TO_RADS:
            return "rad/s", UnitNormalizer.SPEED_TO_RADS[u]
        if u in UnitNormalizer.CURRENT_TO_A:
            return "A", UnitNormalizer.CURRENT_TO_A[u]
        if u in UnitNormalizer.VOLTAGE_TO_V:
            return "V", UnitNormalizer.VOLTAGE_TO_V[u]
        if u in UnitNormalizer.POWER_TO_W:
            return "W", UnitNormalizer.POWER_TO_W[u]
        if u in UnitNormalizer.LENGTH_TO_M:
            return "m", UnitNormalizer.LENGTH_TO_M[u]
        if u in UnitNormalizer.MASS_TO_KG:
            return "kg", UnitNormalizer.MASS_TO_KG[u]
        if u in UnitNormalizer.RESISTANCE_TO_OHM:
            return "Ω", UnitNormalizer.RESISTANCE_TO_OHM[u]
        if u in UnitNormalizer.FREQUENCY_TO_HZ:
            return "Hz", UnitNormalizer.FREQUENCY_TO_HZ[u]
        if u in UnitNormalizer.CAPACITANCE_TO_F:
            return "F", UnitNormalizer.CAPACITANCE_TO_F[u]
        return None, None

    @staticmethod
    def _parse_numeric_range(val_str: str) -> Tuple[Optional[float], Optional[float], Optional[float]]:
        """Parse raw string into value_si, min_si, max_si."""
        if not val_str:
            return None, None, None

        # Clean string
        s = val_str.replace(",", "").strip()

        # Range pattern: e.g. "4.8 - 6.0" or "4.8~6.0" or "10 to 20"
        range_match = re.search(r'([\d\.]+)\s*(?:-|~|to|–)\s*([\d\.]+)', s, re.I)
        if range_match:
            try:
                min_v = float(range_match.group(1))
                max_v = float(range_match.group(2))
                avg_v = (min_v + max_v) / 2.0
                return avg_v, min_v, max_v
            except ValueError:
                pass

        # Tolerance pattern: e.g. "12 ± 1" or "12 +/- 1"
        tol_match = re.search(r'([\d\.]+)\s*(?:±|\+/-)\s*([\d\.]+)', s)
        if tol_match:
            try:
                base_v = float(tol_match.group(1))
                tol = float(tol_match.group(2))
                return base_v, base_v - tol, base_v + tol
            except ValueError:
                pass

        # Percentage tolerance: e.g. "100 ± 5%"
        pct_match = re.search(r'([\d\.]+)\s*(?:±|\+/-)\s*([\d\.]+)%', s)
        if pct_match:
            try:
                base_v = float(pct_match.group(1))
                pct = float(pct_match.group(2)) / 100.0
                return base_v, base_v * (1 - pct), base_v * (1 + pct)
            except ValueError:
                pass

        # Single float number
        num_match = re.search(r'[-+]?\d*\.\d+|\d+', s)
        if num_match:
            try:
                val = float(num_match.group(0))
                return val, val, val
            except ValueError:
                pass

        return None, None, None

    @staticmethod
    def _extract_condition(text: str) -> Optional[str]:
        """Extract inline condition such as '@ 12V', 'stall', 'no-load', 'at 25°C'."""
        cond_parts = []
        
        v_cond = re.search(r'(@?\s*\d+(?:\.\d+)?\s*V|\b(?:at|under)\s*\d+V\b)', text, re.I)
        if v_cond:
            cond_parts.append(v_cond.group(0).strip())

        load_cond = re.search(r'\b(stall|no[- ]?load|rated|max load)\b', text, re.I)
        if load_cond:
            cond_parts.append(load_cond.group(0).strip())

        temp_cond = re.search(r'(@?\s*[-+]?\d+\s*°C|\bat\s*25°C\b)', text, re.I)
        if temp_cond:
            cond_parts.append(temp_cond.group(0).strip())

        return ", ".join(cond_parts) if cond_parts else None

    @staticmethod
    def _infer_unit_from_text(text: str) -> str:
        for unit in ["kg·cm", "kgf·cm", "oz·in", "N·m", "mN·m", "RPM", "rad/s", "mA", "V", "mW", "W", "mm", "cm", "g", "kg", "°C", "°F"]:
            if re.search(rf'\b{re.escape(unit)}\b', text, re.I):
                return unit
        return ""
