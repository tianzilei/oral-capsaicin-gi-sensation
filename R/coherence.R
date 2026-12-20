# Independent point checks for the fixed ten-minute analysis grid.
# Rows must represent the same participants in every input.
coherence_components <- function(signal, rating, month) {
  stopifnot(is.matrix(signal), identical(dim(signal), dim(rating)),
            ncol(signal) == 10L, nrow(signal) == length(month),
            !anyNA(month), all(is.finite(signal)), all(is.finite(rating)))
  f <- as.integer(factor(month))
  counts <- tabulate(f)
  stopifnot(all(counts > 1))
  weight <- counts[f] / (counts[f] - 1)
  basis <- qr.Q(qr(cbind(1, 1:10)), complete = TRUE)[, -1]
  project <- function(z, unit) {
    a <- z - rowMeans(z)
    if (unit) {
      rms <- sqrt(rowMeans(a^2))
      a[rms <= 1e-12, ] <- 0
      keep <- rms > 1e-12
      a[keep, ] <- a[keep, , drop = FALSE] / rms[keep]
    }
    a %*% basis
  }
  within_month <- function(z) {
    z - (rowsum(z, f) / counts)[f, , drop = FALSE]
  }
  parts <- function(z) {
    values <- colSums(z * weight)
    c(values[1], sum(values[-1]))
  }
  estimate <- function(unit) {
    a <- project(signal, unit)
    b <- project(rating, unit)
    x <- within_month(a)
    y <- within_month(b)
    nx <- parts(x^2)
    ny <- parts(y^2)
    cross <- parts(x * y)
    r <- cross / sqrt(nx * ny)
    r[nx <= 1e-20 * sum(a^2) | ny <= 1e-20 * sum(b^2)] <- NA_real_
    c(r_L = r[1], r_R = r[2], delta = r[1] - r[2])
  }
  original <- estimate(FALSE)
  unit <- estimate(TRUE)
  rbind(original = original, unit_rms = unit, unit_minus_original = unit - original)
}

coherence_cv <- function(rating, hbo, month, hr = NULL, detrend = FALSE) {
  stopifnot(is.matrix(rating), ncol(rating) == 10L, length(month) == nrow(rating),
            length(unique(month)) >= 2L, !anyNA(month))
  signals <- list(Y = rating, O = hbo)
  models <- list(T = Y ~ 0 + minute, O = Y ~ 0 + minute + O)
  if (!is.null(hr)) {
    signals$H <- hr
    models$H <- Y ~ 0 + minute + H
    models$HO <- Y ~ 0 + minute + O + H
  }
  d <- as.data.frame(lapply(signals, function(z) {
    stopifnot(identical(dim(z), dim(rating)), all(is.finite(z)))
    if (detrend) {
      z <- t(resid(lm(t(z) ~ seq_len(10))))
    } else {
      z <- z - rowMeans(z)
    }
    as.vector(t(z))
  }))
  d$minute <- factor(rep(1:10, nrow(rating)))
  vapply(models, function(model) {
    error <- numeric(nrow(d))
    for (test in unique(month)) {
      held <- rep(month == test, each = 10)
      fit <- lm(model, data = d[!held, ])
      if (anyNA(coef(fit))) stop("Rank-deficient training model")
      error[held] <- d$Y[held] - predict(fit, newdata = d[held, ])
    }
    mean(error^2)
  }, numeric(1))
}
