# ============================================================================== 
# PROYECTO: PRONOSEQ - Modelado de Precipitaciones (>30 mm / 15 dias)
# VERSION: V4_1_1_refactor
# OBJETIVO:
#   - Separar librerias/configuracion, funciones y ejecucion principal.
#   - Encapsular codigo suelto en funciones reutilizables.
#   - Ejecutar una o varias variantes de split temporal.
#   - Guardar resultados, metricas, predicciones, tuning, modelos, XAI y graficos.
# ============================================================================== 

# ============================================================================== 
# 1) LIBRERIAS Y CONFIGURACION INICIAL
# ============================================================================== 

# Asegura que el entorno tenga todas las dependencias necesarias para reproducir
# el flujo PRONOSEQ completo: preparacion de datos, modelado, metricas, XAI y graficos.
load_libraries <- function() {
  required_pkgs <- c(
    "randomForest", "tidyverse", "caret", "pROC", "rpart", "rpart.plot",
    "lubridate", "patchwork", "knitr"
  )

  missing_pkgs <- required_pkgs[!vapply(required_pkgs, requireNamespace, logical(1), quietly = TRUE)]
  if (length(missing_pkgs) > 0) {
    stop("Faltan paquetes requeridos: ", paste(missing_pkgs, collapse = ", "),
         ". Instalar antes de ejecutar PRONOSEQ.")
  }

  suppressPackageStartupMessages({
    library(randomForest)
    library(tidyverse)
    library(caret)
    library(pROC)
    library(rpart)
    library(rpart.plot)
    library(lubridate)
    library(patchwork)
    library(knitr)
  })
}

# Centraliza las decisiones metodologicas del experimento para que los splits
# temporales, el tuning, las salidas y los criterios de evaluacion sean trazables.
get_default_config <- function() {
  list(
    base_dir = ".",
    data_file = "PRONOSEQ_dataset_PICO.csv",
    output_root = file.path(".", "SALIDAS_R_V4_1_1_refactor"),
    seed = 123,
    target_var = "PPT_GE30_T15",
    date_var = "date",
    estaciones = c("NDJF", "MAMJ", "JASO"),
    split_methods = c(
      "holdout_temporal",
      "rolling_origin",
      "expanding_window",
      "blocked_cv",
      "loyo",
      "buffered_loyo",
      "climate_regime",
      "decade_split",
      "nested_temporal_cv",
      "hindcast_rolling"
    ),
    train_frac = 0.60,
    valid_frac = 0.20,
    min_train_years = 5,
    valid_years_n = 2,
    test_years_n = 1,
    rolling_train_years = 8,
    block_years = 2,
    buffer_years = 1,
    enso_var = "ENSO1_2_ANOM_Tm7",
    enso_nino_thr = 0.5,
    enso_nina_thr = -0.5,
    climate_test_regime = "Nina",
    decade_test_start = NULL,
    threshold_grid = seq(0.10, 0.95, by = 0.01),
    min_sens_threshold = 0.15,
    min_hss_threshold = -1,
    xai_tree_k = 50,
    xai_rpart_cp = 0.01,
    xai_rpart_maxdepth = 4
  )
}

# Define el conjunto de predictores climaticos y meteorologicos que alimentan
# los modelos, manteniendo fija la hipotesis explicativa de la version V4.
get_predictoras_v4 <- function() {
  c(
    "PPT_LE5_Tm20", "N_TMAX_GE35_Tm20", "HR_AVE_Tm5", "ENSO1_2_ANOM_Tm7",
    "MJO_Fase_T0", "MJO_amp_T0", "SST_ANOM_Z1_T0", "SST_ANOM_Z2_T0",
    "SST_ANOM_Z3_T0", "AAO_AVE_Tm15", "BLOQUEO_WEST", "BLOQUEO_CENTRAL",
    "BLOQUEO_EAST", "BLOQUEO_EE", "Z_ANOM_MAX_WEST", "Z_ANOM_MAX_CENTRAL",
    "Z_ANOM_MAX_EAST", "Z_ANOM_MAX_EE", "AREA_PERC_ANOM_WEST_N",
    "AREA_PERC_ANOM_WEST_C", "AREA_PERC_ANOM_WEST_S", "AREA_PERC_ANOM_CENTRAL_N",
    "AREA_PERC_ANOM_CENTRAL_C", "AREA_PERC_ANOM_CENTRAL_S", "AREA_PERC_ANOM_EAST_N",
    "AREA_PERC_ANOM_EAST_C", "AREA_PERC_ANOM_EAST_S", "AREA_PERC_ANOM_EE_N",
    "AREA_PERC_ANOM_EE_C", "AREA_PERC_ANOM_EE_S"
  )
}

# Construye el espacio de busqueda del Random Forest para comparar configuraciones
# bajo el mismo protocolo de validacion y elegir parametros con criterio objetivo.
get_grid_rf_v4 <- function(predictoras) {
  expand.grid(
    mtry = unique(c(floor(sqrt(length(predictoras))), floor(length(predictoras) / 4), floor(length(predictoras) / 3))),
    nodesize = c(1, 2, 3, 5, 10),
    ntree = c(800, 1000),
    classwt_pos = c(0.75, 1, 1.5, 2, 3)
  )
}

# ============================================================================== 
# 2) FUNCIONES: METRICAS, DATOS Y SPLITS
# ============================================================================== 

# Calcula una metrica robusta para eventos desbalanceados, clave para evaluar si
# PRONOSEQ mejora la prediccion de lluvias intensas mas alla del azar.
HSS <- function(obs, pred) {
  obs <- factor(obs, levels = c(0, 1))
  pred <- factor(pred, levels = c(0, 1))
  conf <- table(obs, pred)
  TP <- conf[2, 2]; TN <- conf[1, 1]; FP <- conf[1, 2]; FN <- conf[2, 1]
  numerador <- 2 * (TP * TN - FP * FN)
  denominador <- (TP + FN) * (FN + TN) + (TP + FP) * (FP + TN)
  if (denominador == 0) return(0)
  numerador / denominador
}

# Resume aciertos y errores del pronostico binario para medir el intercambio entre
# deteccion de eventos, falsas alarmas y desempeno general del sistema.
metricas_binarias <- function(obs, pred) {
  obs <- as.numeric(as.character(obs))
  pred <- as.numeric(as.character(pred))
  TP <- sum(pred == 1 & obs == 1, na.rm = TRUE)
  TN <- sum(pred == 0 & obs == 0, na.rm = TRUE)
  FP <- sum(pred == 1 & obs == 0, na.rm = TRUE)
  FN <- sum(pred == 0 & obs == 1, na.rm = TRUE)
  sensitivity <- ifelse((TP + FN) == 0, NA, TP / (TP + FN))
  specificity <- ifelse((TN + FP) == 0, NA, TN / (TN + FP))
  precision <- ifelse((TP + FP) == 0, NA, TP / (TP + FP))
  accuracy <- ifelse((TP + TN + FP + FN) == 0, NA, (TP + TN) / (TP + TN + FP + FN))
  tibble::tibble(
    TP = TP, TN = TN, FP = FP, FN = FN,
    Sensitivity = sensitivity,
    Specificity = specificity,
    Precision = precision,
    Accuracy = accuracy,
    HSS = HSS(obs, pred)
  )
}

# Estima la capacidad discriminativa del modelo evitando fallas cuando un fold no
# contiene ambas clases, algo posible en particiones temporales pequenas.
safe_auc <- function(obs, prob) {
  obs <- factor(obs, levels = c(0, 1))
  if (length(unique(obs[!is.na(obs)])) < 2) return(NA_real_)
  as.numeric(pROC::auc(pROC::roc(obs, prob, quiet = TRUE)))
}

# Evalua la calidad probabilistica de las predicciones, complementando las metricas
# binarias con una medida de calibracion/error de probabilidad.
calc_brier <- function(obs, prob) {
  mean((prob - as.numeric(as.character(obs)))^2, na.rm = TRUE)
}

# Selecciona el umbral operativo que prioriza especificidad sin abandonar requisitos
# minimos de sensibilidad y habilidad, alineando el modelo con un uso precautorio.
opt_threshold_specificity <- function(obs, prob, min_sens, min_hss, thresholds) {
  obs <- as.numeric(as.character(obs))
  tabla <- purrr::map_df(thresholds, function(t) {
    pred <- ifelse(prob > t, 1, 0)
    m <- metricas_binarias(obs, pred)
    dplyr::mutate(
      m,
      Threshold = t,
      Score = ifelse(!is.na(Sensitivity) & Sensitivity >= min_sens & HSS >= min_hss, Specificity, NA_real_)
    )
  })

  tabla_valid <- dplyr::filter(tabla, !is.na(Score))
  if (nrow(tabla_valid) == 0) {
    tabla_valid <- dplyr::filter(tabla, HSS == max(HSS, na.rm = TRUE))
  }

  best <- tabla_valid %>%
    dplyr::arrange(dplyr::desc(Specificity), dplyr::desc(HSS), dplyr::desc(Sensitivity)) %>%
    dplyr::slice(1)

  list(threshold = best$Threshold, metricas = best, tabla_thresholds = tabla)
}

# Carga el dataset base, valida variables obligatorias y agrega estaciones, dejando
# una tabla consistente para entrenar y comparar PRONOSEQ por periodo intra-anual.
load_and_prepare_data <- function(config, predictoras) {
  data_path <- file.path(config$base_dir, config$data_file)
  if (!file.exists(data_path)) stop("No existe el archivo de datos: ", data_path)

  datos <- read.csv(data_path)
  faltantes <- setdiff(c(config$date_var, config$target_var, predictoras), names(datos))
  if (length(faltantes) > 0) stop("Faltan variables en el dataset: ", paste(faltantes, collapse = ", "))

  datos[[config$date_var]] <- as.Date(datos[[config$date_var]])
  datos[[config$target_var]] <- factor(datos[[config$target_var]], levels = c(0, 1))
  datos$mes <- as.numeric(format(datos[[config$date_var]], "%m"))

  datos %>%
    dplyr::mutate(season = dplyr::case_when(
      mes %in% c(11, 12, 1, 2) ~ "NDJF",
      mes %in% c(3, 4, 5, 6) ~ "MAMJ",
      mes %in% c(7, 8, 9, 10) ~ "JASO",
      TRUE ~ NA_character_
    )) %>%
    dplyr::filter(!is.na(season))
}

# Empaqueta cada particion temporal con sus datos y anos asociados para conservar
# la trazabilidad exacta de entrenamiento, validacion y prueba.
# Un fold es una partición concreta del tiempo en tres partes: TRAIN (años usados para entrenar el modelo.), 
# VALID (años usados para elegir hiperparámetros y umbral)  y TEST (años reservados para evaluar el desempeño final).
make_split_object <- function(data_est, train_years, valid_years, test_years, fold_id, method,
                              date_var, excluded_years = integer(0)) {
  data_est <- data_est %>% dplyr::arrange(.data[[date_var]])
  list(
    fold_id = fold_id,
    method = method,
    train = data_est %>% dplyr::filter(lubridate::year(.data[[date_var]]) %in% train_years),
    valid = data_est %>% dplyr::filter(lubridate::year(.data[[date_var]]) %in% valid_years),
    test = data_est %>% dplyr::filter(lubridate::year(.data[[date_var]]) %in% test_years),
    years = list(train = train_years, valid = valid_years, test = test_years, excluded = excluded_years)
  )
}

# Genera variantes de validacion temporal que prueban la robustez del modelo frente
# a distintos escenarios de uso: holdout, rolling, ventanas, LOYO y regimenes climaticos.
split_temporal_multi <- function(data_est, method, config) {
  date_var <- config$date_var
  data_est <- data_est %>% dplyr::arrange(.data[[date_var]])
  years_est <- sort(unique(lubridate::year(data_est[[date_var]])))
  n_years <- length(years_est)
  folds <- list()

  if (n_years < config$min_train_years + config$valid_years_n + config$test_years_n) {
    stop("Muy pocos anios para construir TRAIN/VALID/TEST robusto")
  }

  # Traduce indices temporales en un objeto de split reutilizable, reduciendo
  # duplicacion y manteniendo la misma estructura para todos los metodos.
  add_split <- function(k, train_idx, valid_idx, test_idx, fold_id, excluded_years = integer(0)) {
    make_split_object(
      data_est = data_est,
      train_years = years_est[train_idx],
      valid_years = years_est[valid_idx],
      test_years = years_est[test_idx],
      fold_id = fold_id,
      method = method,
      date_var = date_var,
      excluded_years = excluded_years
    )
  }

  if (method == "holdout_temporal") {
    n_train <- max(2, floor(n_years * config$train_frac))
    n_valid <- max(1, floor(n_years * config$valid_frac))
    idx_valid_end <- min(n_train + n_valid, n_years - 1)
    folds[[1]] <- add_split(1, 1:n_train, (n_train + 1):idx_valid_end, (idx_valid_end + 1):n_years, "holdout_1")
  }

  if (method == "rolling_origin") {
    first_test_pos <- config$rolling_train_years + config$valid_years_n + 1
    k <- 1
    for (i in first_test_pos:(n_years - config$test_years_n + 1)) {
      test_idx <- i:(i + config$test_years_n - 1)
      valid_idx <- (i - config$valid_years_n):(i - 1)
      train_idx <- (i - config$valid_years_n - config$rolling_train_years):(i - config$valid_years_n - 1)
      if (min(train_idx) < 1) next
      folds[[k]] <- add_split(k, train_idx, valid_idx, test_idx, paste0("rolling_", k))
      k <- k + 1
    }
  }

  if (method %in% c("expanding_window", "nested_temporal_cv")) {
    first_test_pos <- config$min_train_years + config$valid_years_n + 1
    k <- 1
    for (i in first_test_pos:(n_years - config$test_years_n + 1)) {
      test_idx <- i:(i + config$test_years_n - 1)
      valid_idx <- (i - config$valid_years_n):(i - 1)
      train_idx <- 1:(i - config$valid_years_n - 1)
      prefix <- ifelse(method == "nested_temporal_cv", "nested_outer_", "expanding_")
      folds[[k]] <- add_split(k, train_idx, valid_idx, test_idx, paste0(prefix, k))
      k <- k + 1
    }
  }

  if (method == "blocked_cv") {
    candidate_starts <- seq(config$min_train_years + config$valid_years_n + 1, n_years, by = config$block_years)
    k <- 1
    for (start in candidate_starts) {
      test_idx <- start:min(start + config$block_years - 1, n_years)
      valid_idx <- max(1, start - config$valid_years_n):(start - 1)
      train_idx <- setdiff(seq_len(start - 1), valid_idx)
      if (length(train_idx) < config$min_train_years || length(test_idx) == 0) next
      folds[[k]] <- add_split(k, train_idx, valid_idx, test_idx, paste0("blocked_", k))
      k <- k + 1
    }
  }

  if (method == "loyo") {
    k <- 1
    candidate_years <- years_est[(config$min_train_years + config$valid_years_n + 1):n_years]
    for (test_year in candidate_years) {
      prior_years <- years_est[years_est < test_year]
      valid_years <- tail(prior_years, config$valid_years_n)
      train_years <- setdiff(years_est[years_est != test_year], valid_years)
      folds[[k]] <- make_split_object(data_est, train_years, valid_years, test_year, paste0("loyo_", test_year), method, date_var)
      k <- k + 1
    }
  }

  if (method == "buffered_loyo") {
    k <- 1
    candidate_years <- years_est[(config$min_train_years + config$valid_years_n + 1):n_years]
    for (test_year in candidate_years) {
      buffer <- seq(test_year - config$buffer_years, test_year + config$buffer_years)
      train_pool <- setdiff(years_est, buffer)
      prior_pool <- train_pool[train_pool < test_year]
      if (length(prior_pool) < config$min_train_years + config$valid_years_n) next
      valid_years <- tail(prior_pool, config$valid_years_n)
      train_years <- setdiff(prior_pool, valid_years)
      folds[[k]] <- make_split_object(data_est, train_years, valid_years, test_year,
                                      paste0("buffered_loyo_", test_year), method, date_var,
                                      excluded_years = setdiff(buffer, test_year))
      k <- k + 1
    }
  }

  if (method == "climate_regime") {
    if (!config$enso_var %in% names(data_est)) stop("No existe la variable ENSO: ", config$enso_var)
    regime_by_year <- data_est %>%
      dplyr::mutate(year_tmp = lubridate::year(.data[[date_var]])) %>%
      dplyr::group_by(year_tmp) %>%
      dplyr::summarise(ENSO_MEDIO = mean(.data[[config$enso_var]], na.rm = TRUE), .groups = "drop") %>%
      dplyr::mutate(Regimen = dplyr::case_when(
        ENSO_MEDIO >= config$enso_nino_thr ~ "Nino",
        ENSO_MEDIO <= config$enso_nina_thr ~ "Nina",
        TRUE ~ "Neutral"
      ))
    test_years <- regime_by_year %>% dplyr::filter(Regimen == config$climate_test_regime) %>% dplyr::pull(year_tmp)
    train_valid_years <- setdiff(years_est, test_years)
    valid_years <- tail(train_valid_years, config$valid_years_n)
    train_years <- setdiff(train_valid_years, valid_years)
    folds[[1]] <- make_split_object(data_est, train_years, valid_years, test_years,
                                    paste0("regime_", config$climate_test_regime), method, date_var)
  }

  if (method == "decade_split") {
    decade_tbl <- tibble::tibble(year_tmp = years_est, decade = floor(year_tmp / 10) * 10)
    decades <- sort(unique(decade_tbl$decade))
    if (!is.null(config$decade_test_start)) decades <- config$decade_test_start
    k <- 1
    for (dec in decades) {
      test_years <- decade_tbl %>% dplyr::filter(decade == dec) %>% dplyr::pull(year_tmp)
      train_valid_years <- setdiff(years_est, test_years)
      prior <- train_valid_years[train_valid_years < min(test_years)]
      if (length(prior) < config$min_train_years + config$valid_years_n) next
      valid_years <- tail(prior, config$valid_years_n)
      train_years <- setdiff(prior, valid_years)
      folds[[k]] <- make_split_object(data_est, train_years, valid_years, test_years,
                                      paste0("decade_", dec), method, date_var)
      k <- k + 1
    }
  }

  if (method == "hindcast_rolling") {
    first_test_pos <- config$min_train_years + config$valid_years_n + 1
    k <- 1
    for (i in first_test_pos:n_years) {
      valid_idx <- (i - config$valid_years_n):(i - 1)
      train_idx <- 1:(i - config$valid_years_n - 1)
      folds[[k]] <- add_split(k, train_idx, valid_idx, i, paste0("hindcast_", years_est[i]))
      k <- k + 1
    }
  }

  if (length(folds) == 0) stop("No se pudieron generar folds para el metodo: ", method)
  folds
}

# ============================================================================== 
# 3) FUNCIONES: MODELADO, TUNING, XAI Y EXPORTACION
# ============================================================================== 

# Arma la formula del modelo a partir del objetivo y los predictores definidos,
# conectando la configuracion cientifica con la interfaz de Random Forest.
rf_formula <- function(target_var, predictoras) {
  as.formula(paste(target_var, "~", paste(predictoras, collapse = " + ")))
}

# Entrena el clasificador principal de PRONOSEQ con pesos de clase ajustables para
# enfrentar el desbalance entre eventos de lluvia intensa y dias sin evento.
entrenar_rf <- function(train, predictoras, target_var, mtry, nodesize, ntree, classwt_pos) {
  randomForest::randomForest(
    formula = rf_formula(target_var, predictoras),
    data = train,
    ntree = ntree,
    mtry = mtry,
    nodesize = nodesize,
    importance = TRUE,
    keep.forest = TRUE,
    keep.inbag = TRUE,
    classwt = c("0" = 1.0, "1" = classwt_pos)
  )
}

# Explora hiperparametros y umbrales usando solo validacion, preservando el test
# temporal como evaluacion independiente del desempeno final.
tunear_en_valid <- function(train, valid, grid_rf, est, fold_id, config, predictoras) {
  tuning_resultados <- vector("list", nrow(grid_rf))

  for (i in seq_len(nrow(grid_rf))) {
    pars <- grid_rf[i, ]
    set.seed(config$seed + 1000 + i)
    modelo_i <- entrenar_rf(train, predictoras, config$target_var, pars$mtry, pars$nodesize, pars$ntree, pars$classwt_pos)
    prob_valid <- predict(modelo_i, newdata = valid, type = "prob")[, "1"]
    opt_valid <- opt_threshold_specificity(
      obs = valid[[config$target_var]],
      prob = prob_valid,
      min_sens = config$min_sens_threshold,
      min_hss = config$min_hss_threshold,
      thresholds = config$threshold_grid
    )
    pred_valid <- ifelse(prob_valid > opt_valid$threshold, 1, 0)
    met_valid <- metricas_binarias(valid[[config$target_var]], pred_valid)

    tuning_resultados[[i]] <- dplyr::bind_cols(
      tibble::tibble(Estacion = est, Fold = fold_id),
      pars,
      tibble::tibble(
        Threshold = opt_valid$threshold,
        AUC_VALID = safe_auc(valid[[config$target_var]], prob_valid),
        Brier_VALID = calc_brier(valid[[config$target_var]], prob_valid)
      ),
      met_valid
    )
  }

  tabla_tuning <- dplyr::bind_rows(tuning_resultados)
  mejor <- tabla_tuning %>%
    dplyr::arrange(dplyr::desc(Specificity), dplyr::desc(HSS), dplyr::desc(AUC_VALID), Brier_VALID) %>%
    dplyr::slice(1)

  list(tabla_tuning = tabla_tuning, mejor = mejor)
}

# Reconstruye el resultado de un fold ya procesado usando el CSV de Tuning guardado,
# evitando repetir el grid search y reduciendo el tiempo de reanudacion a segundos.
resume_fold_from_csv <- function(split, est, tuning_path, config, predictoras) {
  tuning_tbl <- read.csv(tuning_path)

  mejor <- tuning_tbl %>%
    dplyr::arrange(dplyr::desc(Specificity), dplyr::desc(HSS), dplyr::desc(AUC_VALID), Brier_VALID) %>%
    dplyr::slice(1)

  train <- split$train %>% dplyr::select(-dplyr::all_of(config$date_var))
  valid <- split$valid %>% dplyr::select(-dplyr::all_of(config$date_var))
  test  <- split$test  %>% dplyr::select(-dplyr::all_of(config$date_var))

  train[[config$target_var]] <- factor(train[[config$target_var]], levels = c(0, 1))
  valid[[config$target_var]] <- factor(valid[[config$target_var]], levels = c(0, 1))
  test[[config$target_var]]  <- factor(test[[config$target_var]],  levels = c(0, 1))

  train_final <- dplyr::bind_rows(train, valid)

  set.seed(config$seed)
  modelo_final <- entrenar_rf(
    train        = train_final,
    predictoras  = predictoras,
    target_var   = config$target_var,
    mtry         = mejor$mtry,
    nodesize     = mejor$nodesize,
    ntree        = mejor$ntree,
    classwt_pos  = mejor$classwt_pos
  )

  t_final  <- mejor$Threshold
  prob_test <- predict(modelo_final, newdata = test, type = "prob")[, "1"]
  pred_test <- ifelse(prob_test > t_final, 1, 0)
  metricas_test <- metricas_binarias(test[[config$target_var]], pred_test)

  resumen_fold <- dplyr::bind_cols(
    tibble::tibble(
      Estacion      = est,
      Metodo        = split$method,
      Fold          = split$fold_id,
      Threshold     = round(t_final, 3),
      AUC           = round(safe_auc(test[[config$target_var]], prob_test), 3),
      Brier         = round(calc_brier(test[[config$target_var]], prob_test), 3),
      TrainYears    = paste(split$years$train,    collapse = "-"),
      ValidYears    = paste(split$years$valid,    collapse = "-"),
      TestYears     = paste(split$years$test,     collapse = "-"),
      ExcludedYears = paste(split$years$excluded, collapse = "-")
    ),
    metricas_test %>% dplyr::mutate(dplyr::across(where(is.numeric), ~ round(.x, 3))),
    mejor %>% dplyr::select(mtry, nodesize, ntree, classwt_pos)
  )

  predicciones <- tibble::tibble(
    Estacion    = est,
    Metodo      = split$method,
    Fold        = split$fold_id,
    date        = split$test[[config$date_var]],
    observado   = as.numeric(as.character(test[[config$target_var]])),
    probabilidad = prob_test,
    prediccion  = pred_test,
    threshold   = t_final
  )

  list(
    modelo      = modelo_final,
    obs         = test[[config$target_var]],
    prob        = prob_test,
    pred        = pred_test,
    threshold   = t_final,
    metricas    = metricas_test,
    tuning      = tuning_tbl,
    best_params = mejor,
    split_years = split$years,
    resumen_fold = resumen_fold,
    predicciones = predicciones
  )
}

# Ejecuta el ciclo completo de un fold: tuning, reentrenamiento, prediccion en test
# y armado de salidas que permiten comparar desempeno entre estaciones y metodos.
ejecutar_fold <- function(split, est, grid_rf, config, predictoras) {
  train <- split$train %>% dplyr::select(-dplyr::all_of(config$date_var))
  valid <- split$valid %>% dplyr::select(-dplyr::all_of(config$date_var))
  test <- split$test %>% dplyr::select(-dplyr::all_of(config$date_var))

  train[[config$target_var]] <- factor(train[[config$target_var]], levels = c(0, 1))
  valid[[config$target_var]] <- factor(valid[[config$target_var]], levels = c(0, 1))
  test[[config$target_var]] <- factor(test[[config$target_var]], levels = c(0, 1))

  if (nrow(train) == 0 || nrow(valid) == 0 || nrow(test) == 0) {
    stop("Split insuficiente: ", est, " / ", split$fold_id)
  }

  tv <- tunear_en_valid(train, valid, grid_rf, est, split$fold_id, config, predictoras)
  mejor <- tv$mejor
  train_final <- dplyr::bind_rows(train, valid)

  modelo_final <- entrenar_rf(
    train = train_final,
    predictoras = predictoras,
    target_var = config$target_var,
    mtry = mejor$mtry,
    nodesize = mejor$nodesize,
    ntree = mejor$ntree,
    classwt_pos = mejor$classwt_pos
  )

  t_final <- mejor$Threshold
  prob_test <- predict(modelo_final, newdata = test, type = "prob")[, "1"]
  pred_test <- ifelse(prob_test > t_final, 1, 0)
  metricas_test <- metricas_binarias(test[[config$target_var]], pred_test)

  resumen_fold <- dplyr::bind_cols(
    tibble::tibble(
      Estacion = est,
      Metodo = split$method,
      Fold = split$fold_id,
      Threshold = round(t_final, 3),
      AUC = round(safe_auc(test[[config$target_var]], prob_test), 3),
      Brier = round(calc_brier(test[[config$target_var]], prob_test), 3),
      TrainYears = paste(split$years$train, collapse = "-"),
      ValidYears = paste(split$years$valid, collapse = "-"),
      TestYears = paste(split$years$test, collapse = "-"),
      ExcludedYears = paste(split$years$excluded, collapse = "-")
    ),
    metricas_test %>% dplyr::mutate(dplyr::across(where(is.numeric), ~ round(.x, 3))),
    mejor %>% dplyr::select(mtry, nodesize, ntree, classwt_pos)
  )

  predicciones <- tibble::tibble(
    Estacion = est,
    Metodo = split$method,
    Fold = split$fold_id,
    date = split$test[[config$date_var]],
    observado = as.numeric(as.character(test[[config$target_var]])),
    probabilidad = prob_test,
    prediccion = pred_test,
    threshold = t_final
  )

  list(
    modelo = modelo_final,
    obs = test[[config$target_var]],
    prob = prob_test,
    pred = pred_test,
    threshold = t_final,
    metricas = metricas_test,
    tuning = tv$tabla_tuning,
    best_params = mejor,
    split_years = split$years,
    resumen_fold = resumen_fold,
    predicciones = predicciones
  )
}

# Visualiza las variables mas influyentes del Random Forest para interpretar que
# senales atmosfericas sostienen las predicciones de cada estacion.
plot_imp <- function(modelo, titulo, color = "steelblue") {
  vi <- as.data.frame(randomForest::importance(modelo))
  vi$Variable <- rownames(vi)
  vi <- vi %>% dplyr::arrange(dplyr::desc(MeanDecreaseGini)) %>% dplyr::slice_head(n = 15)
  ggplot2::ggplot(vi, ggplot2::aes(x = reorder(Variable, MeanDecreaseGini), y = MeanDecreaseGini)) +
    ggplot2::geom_col(fill = color, width = 0.7) +
    ggplot2::coord_flip() +
    ggplot2::labs(title = titulo, x = "", y = "Gini Importance") +
    ggplot2::theme_minimal()
}

# Identifica el fold mas representativo para la explicabilidad, priorizando habilidad
# y discriminacion antes de generar arboles, reglas e importancias.
seleccionar_mejor_fold <- function(resultados_est) {
  folds_est <- names(resultados_est)
  ranking <- purrr::map_df(folds_est, function(fid) {
    r <- resultados_est[[fid]]$resumen_fold
    tibble::tibble(Fold = fid, HSS = r$HSS, AUC = r$AUC)
  }) %>% dplyr::arrange(dplyr::desc(HSS), dplyr::desc(AUC))
  ranking$Fold[1]
}

# Produce evidencia explicativa por estacion: radiografia de arbol RF, reglas simples
# y grafico de mecanismos para comunicar como decide PRONOSEQ.
exportar_xai_estacion <- function(est, datos, resultados_method, predictoras, config, path_salidas, split_method) {
  fold_best <- seleccionar_mejor_fold(resultados_method[[est]])
  modelo_rf <- resultados_method[[est]][[fold_best]]$modelo

  datos_est <- datos %>%
    dplyr::filter(season == est) %>%
    dplyr::mutate(Evento = ifelse(.data[[config$target_var]] == 1, "Lluvia >30mm", "Seco")) %>%
    dplyr::select(Evento, dplyr::all_of(predictoras)) %>%
    tidyr::drop_na()

  arbol_rf <- randomForest::getTree(modelo_rf, k = config$xai_tree_k, labelVar = TRUE)
  write.csv(arbol_rf, file.path(path_salidas, paste0("XAI_Radiografia_Arbol", config$xai_tree_k, "_", split_method, "_", est, ".csv")), row.names = FALSE)

  arbol_mecanismos <- rpart::rpart(
    Evento ~ ., data = datos_est, method = "class",
    control = rpart::rpart.control(cp = config$xai_rpart_cp, maxdepth = config$xai_rpart_maxdepth)
  )

  reglas <- capture.output(print(rpart.plot::rpart.rules(arbol_mecanismos, cover = TRUE, roundint = FALSE)))
  writeLines(reglas, file.path(path_salidas, paste0("XAI_Reglas_Mecanismos_", split_method, "_", est, ".txt")))

  png(file.path(path_salidas, paste0("XAI_Arbol_Mecanismos_", split_method, "_", est, ".png")), width = 2400, height = 1600, res = 150)
  rpart.plot::prp(arbol_mecanismos, type = 4, extra = 104, box.palette = "RdBu",
                  fallen.leaves = TRUE, cex = 0.7, compress = TRUE,
                  main = paste("Mecanismos de Decision:", est, "-", split_method, "-", fold_best))
  dev.off()

  list(fold_best = fold_best, arbol_rf = arbol_rf, arbol_mecanismos = arbol_mecanismos, reglas = reglas)
}

# Consolida graficos de ROC e importancia para comparar visualmente estaciones dentro
# de un mismo metodo de split temporal.
exportar_graficos_metodo <- function(resultados_method, xai_resultados, config, path_salidas, split_method) {
  png(file.path(path_salidas, paste0("ROC_PRONOSEQ_", split_method, ".png")), width = 1200, height = 450, res = 110)
  par(mfrow = c(1, 3), mar = c(4.5, 4.5, 3, 1), oma = c(0, 0, 2, 0))
  for (est in config$estaciones) {
    fold_best <- xai_resultados[[est]]$fold_best
    obs <- resultados_method[[est]][[fold_best]]$obs
    prob <- resultados_method[[est]][[fold_best]]$prob
    if (length(unique(obs)) >= 2) {
      roc_obj <- pROC::roc(obs, prob, quiet = TRUE)
      auc_val <- round(as.numeric(pROC::auc(roc_obj)), 3)
      plot(roc_obj, main = paste("ROC:", est), col = "darkblue", lwd = 2.5)
      abline(a = 1, b = -1, lty = 2, col = "gray")
      text(0.4, 0.2, paste("AUC =", auc_val), font = 2, cex = 1.2)
    } else {
      plot.new(); title(main = paste("ROC no calculable:", est))
    }
  }
  mtext(paste("Capacidad Discriminativa - PRONOSEQ -", split_method), outer = TRUE, side = 3, cex = 1.1, font = 2)
  dev.off()

  png(file.path(path_salidas, paste0("GINI_PRONOSEQ_", split_method, ".png")), width = 1200, height = 450, res = 110)
  cols <- c(NDJF = "#E41A1C", MAMJ = "#377EB8", JASO = "#4DAF4A")
  p_list <- list()
  for (est in config$estaciones) {
    fold_best <- xai_resultados[[est]]$fold_best
    p_list[[est]] <- plot_imp(resultados_method[[est]][[fold_best]]$modelo, paste(est, "-", fold_best), cols[[est]])
  }
  print(p_list$NDJF | p_list$MAMJ | p_list$JASO)
  dev.off()
}

# Agrega los resultados de folds a nivel estacion para obtener una lectura sintetica
# del desempeno operativo de cada metodo temporal.
resumir_por_estacion <- function(resumen_folds) {
  resumen_folds %>%
    dplyr::group_by(Estacion, Metodo) %>%
    dplyr::summarise(
      Folds = dplyr::n(),
      AUC_media = round(mean(AUC, na.rm = TRUE), 3),
      Brier_medio = round(mean(Brier, na.rm = TRUE), 3),
      HSS_medio = round(mean(HSS, na.rm = TRUE), 3),
      Sensitivity_media = round(mean(Sensitivity, na.rm = TRUE), 3),
      Specificity_media = round(mean(Specificity, na.rm = TRUE), 3),
      Precision_media = round(mean(Precision, na.rm = TRUE), 3),
      Accuracy_media = round(mean(Accuracy, na.rm = TRUE), 3),
      TP_total = sum(TP, na.rm = TRUE),
      TN_total = sum(TN, na.rm = TRUE),
      FP_total = sum(FP, na.rm = TRUE),
      FN_total = sum(FN, na.rm = TRUE),
      .groups = "drop"
    )
}

# ============================================================================== 
# 4) FUNCION PRINCIPAL POR METODO Y FUNCION MAESTRA MULTI-SPLIT
# ============================================================================== 

# Orquesta una corrida completa para un metodo de split: entrena por estacion,
# exporta metricas, predicciones, tuning, modelos explicables y graficos.
run_pronoseq_split <- function(split_method, datos, config, predictoras, grid_rf) {
  path_salidas <- file.path(config$output_root, split_method)
  dir.create(path_salidas, showWarnings = FALSE, recursive = TRUE)

  resultados_method <- list()
  resumen_folds <- list()
  predicciones_folds <- list()
  tuning_folds <- list()

  for (est in config$estaciones) {
    cat("\n", rep("=", 80), "\n", sep = "")
    cat("PRONOSEQ - Estacion:", est, "- Metodo:", split_method, "\n")
    cat(rep("=", 80), "\n", sep = "")

    data_est <- datos %>%
      dplyr::filter(season == est) %>%
      dplyr::select(dplyr::all_of(config$date_var), dplyr::all_of(config$target_var), dplyr::all_of(predictoras)) %>%
      tidyr::drop_na() %>%
      dplyr::arrange(.data[[config$date_var]])

    data_est[[config$target_var]] <- factor(data_est[[config$target_var]], levels = c(0, 1))
    splits <- split_temporal_multi(data_est, split_method, config)
    resultados_method[[est]] <- list()

    for (sp in splits) {
      cat("\nFold:", sp$fold_id, "\n")
      cat("TRAIN:", paste(sp$years$train, collapse = "-"), "\n")
      cat("VALID:", paste(sp$years$valid, collapse = "-"), "\n")
      cat("TEST :", paste(sp$years$test, collapse = "-"), "\n")

      tuning_csv <- file.path(path_salidas, paste0("Tuning_", split_method, "_", est, "_", sp$fold_id, ".csv"))

      if (file.exists(tuning_csv) && file.size(tuning_csv) > 0) {
        cat("[RESUME] CSV de Tuning encontrado. Reconstruyendo fold sin repetir grid search...\n")
        res <- resume_fold_from_csv(sp, est, tuning_csv, config, predictoras)
      } else {
        res <- ejecutar_fold(sp, est, grid_rf, config, predictoras)
        write.csv(res$tuning, tuning_csv, row.names = FALSE)
      }

      resultados_method[[est]][[sp$fold_id]] <- res
      key <- paste(est, sp$fold_id, sep = "_")
      resumen_folds[[key]] <- res$resumen_fold
      predicciones_folds[[key]] <- res$predicciones
      tuning_folds[[key]] <- res$tuning
    }
  }

  resumen_folds_tbl <- dplyr::bind_rows(resumen_folds)
  predicciones_tbl <- dplyr::bind_rows(predicciones_folds)
  tuning_tbl <- dplyr::bind_rows(tuning_folds)
  resumen_estacion_tbl <- resumir_por_estacion(resumen_folds_tbl)

  write.csv(resumen_folds_tbl, file.path(path_salidas, paste0("Resumen_Folds_PRONOSEQ_", split_method, ".csv")), row.names = FALSE)
  write.csv(resumen_estacion_tbl, file.path(path_salidas, paste0("Resumen_Estacion_PRONOSEQ_", split_method, ".csv")), row.names = FALSE)
  write.csv(predicciones_tbl, file.path(path_salidas, paste0("Predicciones_PRONOSEQ_", split_method, ".csv")), row.names = FALSE)
  write.csv(tuning_tbl, file.path(path_salidas, paste0("Tuning_Completo_PRONOSEQ_", split_method, ".csv")), row.names = FALSE)

  xai_resultados <- list()
  for (est in config$estaciones) {
    xai_resultados[[est]] <- exportar_xai_estacion(est, datos, resultados_method, predictoras, config, path_salidas, split_method)
  }
  exportar_graficos_metodo(resultados_method, xai_resultados, config, path_salidas, split_method)

  objeto_salida <- list(
    split_method = split_method,
    config = config,
    variables = predictoras,
    grid_rf = grid_rf,
    resultados = resultados_method,
    resumen_folds = resumen_folds_tbl,
    resumen_estacion = resumen_estacion_tbl,
    predicciones = predicciones_tbl,
    tuning = tuning_tbl,
    xai = xai_resultados,
    output_path = path_salidas
  )

  saveRDS(objeto_salida, file.path(path_salidas, paste0("RF_ppt30t15_PICO_PRONOSEQ_", split_method, ".rds")))

  cat("\n[OK] Metodo completado:", split_method, "\n")
  cat("Salidas:", path_salidas, "\n")
  objeto_salida
}

# Coordina la ejecucion global de PRONOSEQ para uno o varios metodos temporales y
# deja un resumen comparable de todas las variantes evaluadas.
run_pronoseq <- function(config = get_default_config(), split_methods = config$split_methods) {
  load_libraries()
  set.seed(config$seed)
  dir.create(config$output_root, showWarnings = FALSE, recursive = TRUE)

  predictoras <- get_predictoras_v4()
  grid_rf <- get_grid_rf_v4(predictoras)
  datos <- load_and_prepare_data(config, predictoras)

  resultados_globales <- list()
  resumen_global <- list()

  for (method in split_methods) {
    resultados_globales[[method]] <- run_pronoseq_split(
      split_method = method,
      datos = datos,
      config = config,
      predictoras = predictoras,
      grid_rf = grid_rf
    )
    resumen_global[[method]] <- resultados_globales[[method]]$resumen_estacion
  }

  resumen_global_tbl <- dplyr::bind_rows(resumen_global, .id = "MetodoEjecutado")
  write.csv(resumen_global_tbl, file.path(config$output_root, "Resumen_Global_Todos_Los_Splits_PRONOSEQ.csv"), row.names = FALSE)

  saveRDS(
    list(
      config = config,
      variables = predictoras,
      grid_rf = grid_rf,
      resumen_global = resumen_global_tbl,
      resultados_globales = resultados_globales
    ),
    file.path(config$output_root, "PRONOSEQ_V4_1_1_Todos_Los_Splits.rds")
  )

  cat("\n[PROCESO COMPLETADO] PRONOSEQ ejecutado para:", paste(split_methods, collapse = ", "), "\n")
  cat("Directorio raiz de salidas:", config$output_root, "\n")

  invisible(resultados_globales)
}

# ============================================================================== 
# 5) PUNTO DE ENTRADA
# ============================================================================== 
# Uso recomendado:
#   source("Pronoseq_ppt30_t15_V4_1_1_refactor.R")
#   config <- get_default_config()
#    config$base_dir <- "D:/Proyecto_PRONOSEQ_IS15d/data"
#    config$output_root <- "D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS_R_V4_1_1_refactor"
#
#   # Ejecutar una variante:
#   run_pronoseq(config, split_methods = c("holdout_temporal"))
#
#   # Ejecutar todas las variantes configuradas:
#   run_pronoseq(config)

if (sys.nframe() == 0) {
  config <- get_default_config()
  config$base_dir <- "C:/Proyecto_PRONOSEQ_IS15d/data"
  config$output_root <- "C:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS_R_V4_1_1_refactor"
  
  # Para evitar corridas largas accidentales, por defecto ejecuta solo holdout_temporal.
  # Cambiar esta linea por config$split_methods para correr todas las variantes.
  #run_pronoseq(config, split_methods = c("holdout_temporal"))
  
  # Ejecuta todas las variantes configuradas.
  #run_pronoseq(config, split_methods = config$split_methods)
  
  #run_pronoseq(config, split_methods = c("rolling_origin")) #RECOMENDADO 
  
  #run_pronoseq(config, split_methods = c("expanding_window"))#*****INCOMPLETA
  # 
  #run_pronoseq(config, split_methods = c("blocked_cv"))
  # 
  #run_pronoseq(config, split_methods = c("loyo"))
  # 
  #run_pronoseq(config, split_methods = c("buffered_loyo")) #RECOMENDDO
  # 
  # run_pronoseq(config, split_methods = c("climate_regime"))
  # 
  # run_pronoseq(config, split_methods = c("decade_split")) 
  # 
  # run_pronoseq(config, split_methods = c("nested_temporal_cv"))
  # 
   run_pronoseq(config, split_methods = c("hindcast_rolling")) #RECOMENDADO
  
}
