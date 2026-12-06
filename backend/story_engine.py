"""Turn C++17 forensic math metrics + CoinGecko OHLCV into shareable data stories."""

from __future__ import annotations

from typing import Any


def build_forensic_story(meta: dict[str, Any], metrics: dict[str, Any]) -> dict[str, Any]:
    """Generate a plain-English forensic explanation & copy-ready X/newsletter brief."""
    name = meta.get("name", "Solana Pool")
    chg = float(meta.get("price_change_24h_pct") or 0.0)
    reserve = float(meta.get("reserve_usd") or 0.0)
    vol = float(meta.get("volume_24h_usd") or 0.0)
    beta = float(metrics.get("beta_to_sol") or 1.0)
    alpha = float(metrics.get("alpha_24h_pct") or 0.0)
    r_z = float(metrics.get("return_z_score") or 0.0)
    v_z = float(metrics.get("volume_z_score") or 0.0)
    amihud = float(metrics.get("amihud_illiq") or 0.0)
    buy_pct = float(metrics.get("buy_pressure_pct") or 50.0)
    cls = str(metrics.get("catalyst_class") or "SOL_BETA_DRIVEN")

    if cls == "ORGANIC_ALPHA_SURGE":
        headline = f"{name} moved {chg:+.2f}% on independent catalyst alpha ({alpha:+.2f}% decoupled from SOL)."
        why = (
            f"C++17 beta decomposition shows a {beta:.2f}x sensitivity to SOL, leaving {alpha:+.2f}% in "
            f"idiosyncratic alpha. Latest hourly return Z-score is {r_z:+.2f}σ with {v_z:+.2f}σ volume shock "
            f"and {buy_pct:.1f}% buyer share across ${vol:,.0f} 24h volume."
        )
    elif cls == "THIN_LIQ_SPIKE":
        headline = f"{name} moved {chg:+.2f}%, driven primarily by thin pool depth rather than broad volume."
        why = (
            f"Amihud illiquidity registered {amihud:.4f} on ${reserve:,.0f} TVL while latest hourly volume Z-score "
            f"was only {v_z:+.2f}σ. Price sensitivity to order size is elevated."
        )
    else:
        headline = f"{name} moved {chg:+.2f}%, tracking SOL market beta ({beta:.2f}x)."
        why = (
            f"Return attribution indicates {name} closely followed SOL's broader directional move "
            f"(beta {beta:.2f}x, idiosyncratic alpha {alpha:+.2f}%) with {buy_pct:.1f}% buy flow."
        )

    x_thread = (
        f"Why did {name} move {chg:+.2f}% in 24h?\n\n"
        f"• Catalyst Type: {cls.replace('_', ' ')}\n"
        f"• SOL Beta vs Alpha: {beta:.2f}x Beta | {alpha:+.2f}% Alpha\n"
        f"• Shock Z-Scores: Return {r_z:+.2f}σ | Volume {v_z:+.2f}σ\n"
        f"• Liquidity & Flow: ${reserve:,.0f} TVL | {buy_pct:.1f}% Buy Flow | Amihud {amihud:.4f}\n\n"
        f"Data powered by CoinGecko API + SolPulse C++17 Forensics."
    )

    return {
        "headline": headline,
        "narrative": why,
        "x_thread": x_thread,
    }
