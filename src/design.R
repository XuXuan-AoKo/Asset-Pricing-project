# Published fixed-window design, shared by the reference and cross-section estimators.
design <- read.csv("experiments/design.csv")
train_rows <- seq_len(design$training_months)
n_refit <- design$training_months + design$validation_months
valid_rows <- seq.int(design$training_months + 1L, n_refit)
l0 <- seq(0, design$mean_max, by=design$mean_step)
ridge_power <- seq(design$ridge_start_power, design$ridge_end_power, by=design$ridge_power_step)
