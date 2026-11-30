args <- commandArgs(trailingOnly = TRUE)
dir <- args[[1]]
data <- read.csv(file.path(dir, "nobel-paired.csv"))
data <- subset(data, scale == "common" & strategy != "B2")
pdf(file.path(dir, "nobel-compromis.pdf"), width = 8, height = 4.6)
par(mfrow = c(1, 3), mar = c(4.5, 4.2, 3, 0.8), oma = c(0, 0, 1, 0))
for (target in c("A", "B", "C")) {
  chosen <- data[data$target == target, ]
  plot(chosen$tv, chosen$coverage, type = "n", xlim = range(data$tv), ylim = range(data$coverage),
       xlab = "Variation totale", ylab = "Couverture des templates", main = paste("Cible", target))
  for (seed in unique(chosen$seed)) {
    pair <- chosen[chosen$seed == seed, ]
    lines(pair$tv, pair$coverage, col = "#aeb9c5")
    points(pair$tv, pair$coverage, pch = 19, col = ifelse(pair$strategy == "B0", "#a44b24", "#17648a"))
  }
  if (target == "A") legend("topright", legend = c("B0", "B1/B2"), pch = 19,
                           col = c("#a44b24", "#17648a"), bty = "n")
}
dev.off()
