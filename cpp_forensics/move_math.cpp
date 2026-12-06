#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif

extern "C" {

struct ForensicInputC {
    double token_returns[24];
    double token_volumes[24];
    double sol_returns[24];
    int32_t len;
    double buys_24h;
    double sells_24h;
};

struct ForensicResultC {
    double beta_to_sol;
    double alpha_24h_pct;
    double return_z_score;
    double volume_z_score;
    double amihud_illiq;
    double buy_pressure_pct;
    int32_t catalyst_class; // 0=SOL_BETA_DRIVEN, 1=ORGANIC_ALPHA_SURGE, 2=THIN_LIQ_SPIKE
};

EXPORT double analyze_moves_batch(
    const ForensicInputC* inputs,
    ForensicResultC* outputs,
    int32_t count
) {
    auto t0 = std::chrono::high_resolution_clock::now();
    for (int32_t i = 0; i < count; ++i) {
        int32_t n = std::max(2, std::min(24, inputs[i].len));

        double mean_r = 0.0, mean_s = 0.0, mean_v = 0.0;
        for (int32_t k = 0; k < n; ++k) {
            mean_r += inputs[i].token_returns[k];
            mean_s += inputs[i].sol_returns[k];
            mean_v += inputs[i].token_volumes[k];
        }
        mean_r /= n;
        mean_s /= n;
        mean_v /= n;

        double cov_rs = 0.0, var_s = 0.0, var_r = 0.0, var_v = 0.0;
        double amihud_sum = 0.0;
        for (int32_t k = 0; k < n; ++k) {
            double dr = inputs[i].token_returns[k] - mean_r;
            double ds = inputs[i].sol_returns[k] - mean_s;
            double dv = inputs[i].token_volumes[k] - mean_v;
            cov_rs += dr * ds;
            var_s += ds * ds;
            var_r += dr * dr;
            var_v += dv * dv;
            amihud_sum += std::abs(inputs[i].token_returns[k]) / std::max(1.0, inputs[i].token_volumes[k] / 1e6);
        }

        double beta = (var_s > 1e-12) ? (cov_rs / var_s) : 1.0;
        beta = std::max(-5.0, std::min(5.0, beta));

        double last_r = inputs[i].token_returns[n - 1];
        double last_s = inputs[i].sol_returns[n - 1];
        double last_v = inputs[i].token_volumes[n - 1];

        double std_r = std::sqrt(std::max(1e-12, var_r / n));
        double std_v = std::sqrt(std::max(1e-12, var_v / n));

        double r_z = (last_r - mean_r) / std_r;
        double v_z = (last_v - mean_v) / std_v;

        double total_r = mean_r * n;
        double total_s = mean_s * n;
        double alpha_pct = (total_r - beta * total_s) * 100.0;
        double amihud = amihud_sum / n;

        double buys = std::max(0.0, inputs[i].buys_24h);
        double sells = std::max(0.0, inputs[i].sells_24h);
        double buy_pct = (buys + sells > 0.0) ? (buys / (buys + sells)) * 100.0 : 50.0;

        int32_t cls = 0;
        if (amihud > 0.8 && std::abs(r_z) > 1.5 && v_z < 1.0) {
            cls = 2; // THIN_LIQ_SPIKE
        } else if (std::abs(alpha_pct) > std::abs(beta * total_s * 100.0)) {
            cls = 1; // ORGANIC_ALPHA_SURGE
        }

        outputs[i].beta_to_sol = std::round(beta * 1000.0) / 1000.0;
        outputs[i].alpha_24h_pct = std::round(alpha_pct * 100.0) / 100.0;
        outputs[i].return_z_score = std::round(r_z * 100.0) / 100.0;
        outputs[i].volume_z_score = std::round(v_z * 100.0) / 100.0;
        outputs[i].amihud_illiq = std::round(amihud * 10000.0) / 10000.0;
        outputs[i].buy_pressure_pct = std::round(buy_pct * 10.0) / 10.0;
        outputs[i].catalyst_class = cls;
    }
    auto t1 = std::chrono::high_resolution_clock::now();
    return std::chrono::duration<double, std::micro>(t1 - t0).count();
}

}
