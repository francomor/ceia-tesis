# ==============================================================================

# PROYECTO: PRONOSEQ - Modelado de Precipitaciones (>30 mm) V5

# INVESTIGADORES: Pablo Vazquez - INTA EEA Anguil
#                 Gabriela Minetti - FAC. ING. UNLPAM

# REVISIÓN METODOLÓGICA: Optimización física + reducción de sesgo a "seco"

# VERSIÓN: V5 FINAL - SIN LEAKAGE + INTERACCIONES FÍSICAS

# ==============================================================================

# ==============================================================================

# 🎯 OBJETIVO CIENTÍFICO

# ==============================================================================

# Este modelo NO busca solamente maximizar accuracy.

#

# El objetivo físico es:

#

# Detectar condiciones favorables para la ruptura de sequías

# y transición hacia eventos convectivos de interes agronómico (>30 mm).

#

# Por lo tanto:

#

# ✔ Se prioriza:

# - Sensitivity

# - HSS

# - AUC

#

# ❌ NO se prioriza:

# - Specificity extrema

#

# Porque un modelo demasiado conservador:

# "aprende a decir siempre NO LLUEVE"

#

# y pierde los mecanismos físicos de transición.

# ==============================================================================

# ==============================================================================

# 1️⃣ LIBRERÍAS

# ==============================================================================

library(randomForest)
library(tidyverse)
library(caret)
library(pROC)
library(rpart)
library(rpart.plot)
library(rattle)
library(lubridate)
library(patchwork)
library(knitr)
library(PRROC)

# ==============================================================================

# 2️⃣ WORKSPACE GLOBAL

# ==============================================================================

base_dir <- "D:/Proyecto_PRONOSEQ_IS15d"

data_dir <- file.path(base_dir, "data")

output_dir <- file.path(
  base_dir,
  "Resultados",
  "SALIDAS_R",
  "PICO_con_viento_850hPa_V5"
)

dir.create(output_dir,
           recursive = TRUE,
           showWarnings = FALSE)

cat("Workspace configurado correctamente\n")
cat("DATA:", data_dir, "\n")
cat("OUTPUT:", output_dir, "\n")

# ==============================================================================

# 3️⃣ FUNCIONES AUXILIARES

# ==============================================================================

# ------------------------------------------------------------------------------

# Heidke Skill Score

# ------------------------------------------------------------------------------

HSS <- function(obs, pred) {
  
  obs  <- factor(obs, levels = c(0,1))
  pred <- factor(pred, levels = c(0,1))
  
  conf <- table(obs, pred)
  
  TP <- conf[2,2]
  TN <- conf[1,1]
  FP <- conf[1,2]
  FN <- conf[2,1]
  
  numerador <- 2 * (TP * TN - FP * FN)
  
  denominador <- (TP + FN) * (FN + TN) +
    (TP + FP) * (FP + TN)
  
  if(denominador == 0) return(0)
  
  return(numerador / denominador)
}

# ------------------------------------------------------------------------------

# Métricas binarias

# ------------------------------------------------------------------------------

metricas_binarias <- function(obs, pred){
  
  obs  <- as.numeric(as.character(obs))
  pred <- as.numeric(as.character(pred))
  
  TP <- sum(pred == 1 & obs == 1, na.rm = TRUE)
  TN <- sum(pred == 0 & obs == 0, na.rm = TRUE)
  FP <- sum(pred == 1 & obs == 0, na.rm = TRUE)
  FN <- sum(pred == 0 & obs == 1, na.rm = TRUE)
  
  sensitivity <- ifelse((TP + FN) == 0,
                        NA,
                        TP / (TP + FN))
  
  specificity <- ifelse((TN + FP) == 0,
                        NA,
                        TN / (TN + FP))
  
  precision <- ifelse((TP + FP) == 0,
                      NA,
                      TP / (TP + FP))
  
  accuracy <- (TP + TN) / (TP + TN + FP + FN)
  
  hss <- HSS(obs, pred)
  
  tibble(
    TP = TP,
    TN = TN,
    FP = FP,
    FN = FN,
    Sensitivity = sensitivity,
    Specificity = specificity,
    Precision = precision,
    Accuracy = accuracy,
    HSS = hss
  )
}

# ------------------------------------------------------------------------------
# Plot importancia GINI
# ------------------------------------------------------------------------------

plot_imp <- function(modelo, titulo, color){
  
  vi <- as.data.frame(randomForest::importance(modelo))
  
  vi$Variable <- rownames(vi)
  
  vi <- vi %>%
    arrange(desc(MeanDecreaseGini)) %>%
    head(20)
  
  ggplot(
    vi,
    aes(
      x = reorder(Variable, MeanDecreaseGini),
      y = MeanDecreaseGini
    )
  ) +
    
    geom_col(
      fill = color,
      width = 0.7
    ) +
    
    coord_flip() +
    
    labs(
      title = titulo,
      x = "",
      y = "MeanDecreaseGini"
    ) +
    
    theme_minimal()
}
# ------------------------------------------------------------------------------

# Optimización de threshold

# NUEVO:

# Se prioriza detectar eventos reales

# y NO maximizar especificidad.

# ------------------------------------------------------------------------------

opt_threshold_eventos <- function(
    obs,
    prob,
    min_sens = 0.20,
    thresholds = seq(0.30, 0.75, by = 0.01)
){
  
  obs <- as.numeric(as.character(obs))
  
  tabla <- map_df(thresholds, function(t){
    
    pred <- ifelse(prob > t, 1, 0)
    
    m <- metricas_binarias(obs, pred)
    
    tibble(
      Threshold = t,
      Sensitivity = m$Sensitivity,
      Specificity = m$Specificity,
      HSS = m$HSS,
      Precision = m$Precision
    )
    
    
  })
  
  # Filtrar thresholds muy malos
  
  tabla <- tabla %>%
    filter(Sensitivity >= min_sens)
  
  # SCORE METEOROLÓGICO
  
  #
  
  # Se prioriza:
  
  # HSS + Sensitivity
  
  #
  
  # porque buscamos:
  
  # detectar ruptura de sequía
  
  tabla <- tabla %>%
    mutate(
      SCORE_FINAL =
        (0.45 * HSS) +
        (0.35 * Sensitivity) +
        (0.20 * Specificity)
    )
  
  best <- tabla %>%
    arrange(desc(SCORE_FINAL)) %>%
    slice(1)
  
  return(list(
    threshold = best$Threshold,
    tabla = tabla,
    best = best
  ))
}

# ------------------------------------------------------------------------------

# Split temporal SIN leakage

# ------------------------------------------------------------------------------

split_temporal_estacion <- function(
    data_est,
    train_frac = 0.60,
    valid_frac = 0.20
){
  
  data_est <- data_est %>%
    arrange(date)
  
  years_est <- sort(unique(year(data_est$date)))
  
  n_years <- length(years_est)
  
  if(n_years < 5){
    stop("Muy pocos años para split robusto")
  }
  
  n_train <- max(2, floor(n_years * train_frac))
  n_valid <- max(1, floor(n_years * valid_frac))
  
  idx_valid_end <- min(n_train + n_valid,
                       n_years - 1)
  
  train_years <- years_est[1:n_train]
  
  valid_years <- years_est[(n_train + 1):idx_valid_end]
  
  test_years <- years_est[(idx_valid_end + 1):n_years]
  
  list(
    train = data_est %>%
      filter(year(date) %in% train_years),
    
    
    valid = data_est %>%
      filter(year(date) %in% valid_years),
    
    test = data_est %>%
      filter(year(date) %in% test_years),
    
    years = list(
      train = train_years,
      valid = valid_years,
      test = test_years
    )
    
    
  )
}

# ------------------------------------------------------------------------------

# Entrenamiento RF

# NUEVO:

# Más sensibilidad a eventos extremos

# ------------------------------------------------------------------------------

entrenar_rf <- function(
    train,
    mtry,
    nodesize,
    ntree,
    classwt_pos
){
  
  randomForest(
    
    
    formula = as.formula(
      paste(
        "PPT_GE30_T15 ~",
        paste(predictoras, collapse = " + ")
      )
    ),
    
    data = train,
    
    ntree = ntree,
    
    mtry = mtry,
    
    nodesize = nodesize,
    
    importance = TRUE,
    
    keep.forest = TRUE,
    
    # 🔥 MUY IMPORTANTE
    #
    # Se aumenta peso de eventos >30 mm
    #
    # para evitar que el modelo
    # aprenda solamente "seco"
    
    classwt = c(
      "0" = 1,
      "1" = classwt_pos
    )
    
    )
}

# ==============================================================================

# 4️⃣ CARGA DE DATOS

# ==============================================================================

datos <- read.csv(
  file.path(data_dir, "PRONOSEQ_dataset_PICO.csv")
)

datos$date <- as.Date(datos$date)

datos$PPT_GE30_T15 <- as.factor(datos$PPT_GE30_T15)

datos$mes <- as.numeric(format(datos$date, "%m"))

# ------------------------------------------------------------------------------

# Estaciones

# ------------------------------------------------------------------------------

datos <- datos %>%
  mutate(
    season = case_when(
      mes %in% c(11,12,1,2) ~ "NDJF",
      mes %in% c(3,4,5,6) ~ "MAMJ",
      mes %in% c(7,8,9,10) ~ "JASO",
      TRUE ~ NA_character_
    )
  ) %>%
  filter(!is.na(season))

# ==============================================================================

# 5️⃣ VARIABLES DE INTERACCIÓN FÍSICA (NUEVO)

# ==============================================================================

#

# HIPÓTESIS FÍSICA:

#

# ✔ Sequía prolongada favorece acumulación de energía

#

# ✔ PERO:

# calor extremo persistente puede:

#

# - secar capa límite

# - aumentar CIN

# - inhibir convección

#

# RF detecta MUCHO mejor estos mecanismos

# cuando se incluyen explícitamente

# las interacciones.

# ==============================================================================

datos <- datos %>%
  mutate(
    
    
    # Sequía + calor extremo
    SEQ_CALOR =
      PPT_LE5_Tm20 * N_TMAX_GE35_Tm20,
    
    # Sequía + humedad
    SEQ_HUMEDAD =
      PPT_LE5_Tm20 * HR_AVE_Tm5,
    
    # Calor + humedad
    CALOR_HUMEDAD =
      N_TMAX_GE35_Tm20 * HR_AVE_Tm5
    
    
  )

# ==============================================================================

# 6️⃣ VARIABLES PREDICTORAS

# ==============================================================================

predictoras <- c(
  
  "PPT_LE5_Tm20",
  "N_TMAX_GE35_Tm20",
  
  "SEQ_CALOR",
  "SEQ_HUMEDAD",
  "CALOR_HUMEDAD",
  
  "T850_T500_AVE_Tm3",
  "T850_T500_anom_Tm3",
  "N_dias_T850_T500_GE30_Tm5",
  
  "HR_AVE_Tm5",
  "V850_AVE_Tm5",
  "HR500_AVE_Tm3",
  "N_HR500_LE35_Tm5",
  
  "ENSO1_2_ANOM_Tm7",
  
  "MJO_Fase_T0",
  "MJO_amp_T0",
  
  "SST_ANOM_Z1_T0",
  "SST_ANOM_Z2_T0",
  "SST_ANOM_Z3_T0",
  
  "AAO_AVE_Tm15",
  
  "BLOQUEO_WEST",
  "BLOQUEO_CENTRAL",
  "BLOQUEO_EAST",
  "BLOQUEO_EE",
  
  "Z_ANOM_MAX_WEST",
  "Z_ANOM_MAX_CENTRAL",
  "Z_ANOM_MAX_EAST",
  "Z_ANOM_MAX_EE",
  
  "AREA_PERC_ANOM_WEST_N",
  "AREA_PERC_ANOM_WEST_C",
  "AREA_PERC_ANOM_WEST_S",
  
  "AREA_PERC_ANOM_CENTRAL_N",
  "AREA_PERC_ANOM_CENTRAL_C",
  "AREA_PERC_ANOM_CENTRAL_S",
  
  "AREA_PERC_ANOM_EAST_N",
  "AREA_PERC_ANOM_EAST_C",
  "AREA_PERC_ANOM_EAST_S",
  
  "AREA_PERC_ANOM_EE_N",
  "AREA_PERC_ANOM_EE_C",
  "AREA_PERC_ANOM_EE_S"
)

# ==============================================================================

# 7️⃣ GRID DE HIPERPARÁMETROS

# ==============================================================================

#

# NUEVO:

#

# ✔ árboles más profundos

# ✔ más sensibilidad

# ✔ más capacidad de interacción

# ==============================================================================

grid_rf <- expand.grid(
  
  mtry = c(
    floor(sqrt(length(predictoras))),
    floor(length(predictoras)/3)
  ),
  
  # 🔥 Menor nodesize
  
  # árboles más flexibles
  
  nodesize = c(2,3,5),
  
  # 🔥 Más árboles
  
  # mayor estabilidad
  
  ntree = c(800,1000),
  
  # 🔥 Peso eventos extremos
  
  classwt_pos = c(1.5,2,3)
)

# ==============================================================================

# 8️⃣ ENTRENAMIENTO PRINCIPAL

# ==============================================================================

resultados <- list()

estaciones <- c("NDJF", "MAMJ", "JASO")

set.seed(123)

for(est in estaciones){
  
  cat("\n", rep("=", 70), "\n")
  cat("ENTRENANDO:", est, "\n")
  cat(rep("=", 70), "\n")
  
  # --------------------------------------------------------------------------
  
  # Filtrado estación
  
  # --------------------------------------------------------------------------
  
  data_est <- datos %>%
    filter(season == est) %>%
    select(
      date,
      PPT_GE30_T15,
      all_of(predictoras)
    ) %>%
    drop_na()
  
  data_est$PPT_GE30_T15 <- factor(
    data_est$PPT_GE30_T15,
    levels = c(0,1)
  )
  
  # --------------------------------------------------------------------------
  
  # Split temporal
  
  # --------------------------------------------------------------------------
  
  split <- split_temporal_estacion(data_est)
  
  train <- split$train %>% select(-date)
  
  valid <- split$valid %>% select(-date)
  
  test <- split$test %>% select(-date)
  
  tuning_resultados <- list()
  
  # --------------------------------------------------------------------------
  
  # TUNING
  
  # --------------------------------------------------------------------------
  
  for(i in seq_len(nrow(grid_rf))){
    
    
    pars <- grid_rf[i,]
    
    cat("Probando configuración:", i, "\n")
    
    modelo_i <- entrenar_rf(
      
      train = train,
      
      mtry = pars$mtry,
      
      nodesize = pars$nodesize,
      
      ntree = pars$ntree,
      
      classwt_pos = pars$classwt_pos
    )
    
    # ----------------------------------------------------------------------
    # Probabilidades VALID
    # ----------------------------------------------------------------------
    
    prob_valid <- predict(
      modelo_i,
      newdata = valid,
      type = "prob"
    )[, "1"]
    
    # ----------------------------------------------------------------------
    # Threshold óptimo
    # ----------------------------------------------------------------------
    
    opt_valid <- opt_threshold_eventos(
      obs = valid$PPT_GE30_T15,
      prob = prob_valid
    )
    
    t_opt <- opt_valid$threshold
    
    pred_valid <- ifelse(prob_valid > t_opt, 1, 0)
    
    met_valid <- metricas_binarias(
      valid$PPT_GE30_T15,
      pred_valid
    )
    
    # ----------------------------------------------------------------------
    # Guardar resultados
    # ----------------------------------------------------------------------
    
    tuning_resultados[[i]] <- bind_cols(
      
      pars,
      
      tibble(
        
        Threshold = t_opt,
        
        AUC_VALID = as.numeric(
          auc(
            roc(
              valid$PPT_GE30_T15,
              prob_valid,
              quiet = TRUE
            )
          )
        ),
        
        Brier_VALID = mean(
          (
            prob_valid -
              as.numeric(
                as.character(valid$PPT_GE30_T15)
              )
          )^2,
          na.rm = TRUE
        )
      ),
      
      met_valid
    )
    
    
  }
  
  # --------------------------------------------------------------------------
  
  # Tabla tuning
  
  # --------------------------------------------------------------------------
  
  tabla_tuning <- bind_rows(tuning_resultados)
  
  # --------------------------------------------------------------------------
  
  # NUEVO CRITERIO DE SELECCIÓN
  
  #
  
  # YA NO PRIORIZA SPECIFICITY
  
  # --------------------------------------------------------------------------
  
  mejor <- tabla_tuning %>%
    mutate(
      
      
      SCORE_FINAL =
        (0.45 * HSS) +
        (0.35 * Sensitivity) +
        (0.20 * Specificity)
      
    ) %>%
    arrange(
      desc(SCORE_FINAL),
      desc(AUC_VALID)
    ) %>%
    slice(1)
  
  
  print(mejor)
  
  # --------------------------------------------------------------------------
  
  # Entrenamiento FINAL
  
  # --------------------------------------------------------------------------
  
  train_final <- bind_rows(train, valid)
  
  modelo_final <- entrenar_rf(
    
    
    train = train_final,
    
    mtry = mejor$mtry,
    
    nodesize = mejor$nodesize,
    
    ntree = mejor$ntree,
    
    classwt_pos = mejor$classwt_pos
    
    
  )
  
  # --------------------------------------------------------------------------
  
  # TEST FINAL
  
  # --------------------------------------------------------------------------
  
  t_final <- mejor$Threshold
  
  prob_test <- predict(
    modelo_final,
    newdata = test,
    type = "prob"
  )[, "1"]
  
  pred_test <- ifelse(prob_test > t_final, 1, 0)
  
  metricas_test <- metricas_binarias(
    test$PPT_GE30_T15,
    pred_test
  )
  
  roc_test <- roc(
    test$PPT_GE30_T15,
    prob_test,
    quiet = TRUE
  )
  
  # --------------------------------------------------------------------------
  
  # Guardar resultados
  
  # --------------------------------------------------------------------------
  
  resultados[[est]] <- list(
    
    
    modelo = modelo_final,
    
    obs = test$PPT_GE30_T15,
    
    prob = prob_test,
    
    pred = pred_test,
    
    threshold = t_final,
    
    ROC = roc_test,
    
    AUC = auc(roc_test),
    
    metricas = metricas_test,
    
    tuning = tabla_tuning,
    
    best_params = mejor,
    
    split_years = split$years
    
    
  )
  
  # --------------------------------------------------------------------------
  # EXPORTACIÓN PROBABILIDADES TEST
  # --------------------------------------------------------------------------
  
  probabilidades_test <- tibble(
    
    Observado = test$PPT_GE30_T15,
    
    Probabilidad = prob_test,
    
    Prediccion = pred_test
    
  )
  
  write.csv(
    
    probabilidades_test,
    
    file.path(
      output_dir,
      paste0("Probabilidades_TEST_", est, ".csv")
    ),
    
    row.names = FALSE
  )
  
  # --------------------------------------------------------------------------
  # MATRIZ DE CONFUSIÓN
  # --------------------------------------------------------------------------
  
  cm <- confusionMatrix(
    factor(pred_test, levels = c(0,1)),
    factor(test$PPT_GE30_T15, levels = c(0,1)),
    positive = "1"
  )
  
  cm_df <- as.data.frame(cm$table)
  
  write.csv(
    
    cm_df,
    
    file.path(
      output_dir,
      paste0("Matriz_Confusion_", est, ".csv")
    ),
    
    row.names = FALSE
  )
  
  # --------------------------------------------------------------------------
  # IMPORTANCIA GINI CSV
  # --------------------------------------------------------------------------
  
  imp <- randomForest::importance(modelo_final)
  
  write.csv(
    
    imp,
    
    file.path(
      output_dir,
      paste0("GINI_Importance_", est, ".csv")
    )
    
  )
  
  # --------------------------------------------------------------------------
  # GRÁFICO GINI PNG
  # --------------------------------------------------------------------------
  
  gini_plot <- plot_imp(
    
    modelo_final,
    
    paste("Importancia RF -", est),
    
    "darkred"
  )
  
  ggsave(
    
    filename = file.path(
      output_dir,
      paste0("GINI_Plot_", est, ".png")
    ),
    
    plot = gini_plot,
    
    width = 10,
    height = 7,
    dpi = 300
  )
  
  # --------------------------------------------------------------------------
  # CURVA PR (Precision Recall)
  # --------------------------------------------------------------------------
  
  pr <- pr.curve(
    
    scores.class0 =
      prob_test[test$PPT_GE30_T15 == 1],
    
    scores.class1 =
      prob_test[test$PPT_GE30_T15 == 0],
    
    curve = TRUE
  )
  
  png(
    
    filename = file.path(
      output_dir,
      paste0("PR_Curve_", est, ".png")
    ),
    
    width = 1800,
    height = 1400,
    res = 150
  )
  
  plot(pr)
  
  dev.off()
  
  # --------------------------------------------------------------------------
  # CURVA OOB
  # --------------------------------------------------------------------------
  
  png(
    
    filename = file.path(
      output_dir,
      paste0("OOB_Error_", est, ".png")
    ),
    
    width = 1800,
    height = 1200,
    res = 150
  )
  
  plot(modelo_final)
  
  dev.off()
  
  # --------------------------------------------------------------------------
  
  # Exportar tuning
  
  # --------------------------------------------------------------------------
  
  write.csv(
    
    
    tabla_tuning,
    
    file.path(
      output_dir,
      paste0("Tuning_RF_", est, ".csv")
    ),
    
    row.names = FALSE
   
    
  )
  
  cat("\n[OK] Modelo finalizado:", est, "\n")
}

# ==============================================================================

# 9️⃣ RESUMEN FINAL

# ==============================================================================

resumen_final <- map_df(names(resultados), function(est){
  m <- resultados[[est]]$metricas
  bp <- resultados[[est]]$best_params
  
  tibble(
    Estacion = est,
    Threshold = round(resultados[[est]]$threshold, 3),
    AUC = round(as.numeric(resultados[[est]]$AUC), 3),
    HSS = round(m$HSS, 3),
    Sensitivity = round(m$Sensitivity, 3),
    Specificity = round(m$Specificity, 3),
    Precision = round(m$Precision, 3),
    Accuracy = round(m$Accuracy, 3),
    TP = m$TP,
    TN = m$TN,
    FP = m$FP,
    FN = m$FN,
    mtry = bp$mtry,
    nodesize = bp$nodesize,
    ntree = bp$ntree,
    classwt_pos = bp$classwt_pos
  )
})

print(resumen_final)

# --- CORRECCIÓN AQUÍ: Separar las exportaciones correctamente ---

# Exportación 1: Resumen General
write.csv(
  resumen_final,
  file.path(output_dir, "Resumen_Modelos_PRONOSEQ_V5.csv"),
  row.names = FALSE
)

# Exportación 2: Solo Thresholds
thresholds_df <- tibble(
  Estacion = names(resultados),
  Threshold = map_dbl(resultados, "threshold")
)

write.csv(
  thresholds_df,
  file.path(output_dir, "Thresholds_Optimos.csv"),
  row.names = FALSE
)
  
  # ------------------------------------------------------------------------------
  # Exportación resumen final
  # ------------------------------------------------------------------------------
  
  write.csv(
    
    resumen_final,
    
    file.path(
      output_dir,
      "Resumen_Modelos_PRONOSEQ_V5.csv"
    ),
    
    row.names = FALSE
  )
# ==============================================================================

# 🔟 ANÁLISIS EXPLICATIVO (XAI)

# ==============================================================================

#

# NUEVO:

#

# Árboles más profundos para detectar:

#

# ✔ sequía + humedad

# ✔ sequía + calor extremo

# ✔ mecanismos inhibitorios

#

# maxdepth = 6

# ==============================================================================

for(est in estaciones){
  
  cat("\nAnalizando mecanismos:", est, "\n")
  
  datos_est <- datos %>%
    filter(season == est) %>%
    mutate(
      Evento = ifelse(
        PPT_GE30_T15 == 1,
        "Evento",
        "Seco"
      )
    )
  
  arbol_mecanismos <- rpart(
    
    
    Evento ~ .,
    
    data = datos_est[, c("Evento", predictoras)],
    
    method = "class",
    
    control = rpart.control(
      
      cp = 0.003,
      
      maxdepth = 6,
      
      minsplit = 25,
      
      minbucket = 10
    )
    
    
  )
  
  # --------------------------------------------------------------------------
  
  # Reglas
  
  # --------------------------------------------------------------------------
  
  reglas <- capture.output(
    
    
    print(
      rpart.rules(
        arbol_mecanismos,
        cover = TRUE,
        roundint = FALSE
      )
    )
    
    
  )
  
  writeLines(
    
    
    reglas,
    
    file.path(
      output_dir,
      paste0(
        "Reglas_Mecanismos_",
        est,
        ".txt"
      )
    )
    
    
  )
  
  # --------------------------------------------------------------------------
  
  # PNG árbol
  
  # --------------------------------------------------------------------------
  
  png(
    
    
    filename = file.path(
      output_dir,
      paste0(
        "Arbol_Mecanismos_",
        est,
        ".png"
      )
    ),
    
    width = 2600,
    height = 1800,
    res = 160
    
    
  )
  
  prp(
    
    
    arbol_mecanismos,
    
    type = 4,
    
    extra = 104,
    
    box.palette = "RdBu",
    
    fallen.leaves = TRUE,
    
    cex = 0.7,
    
    compress = TRUE,
    
    main = paste(
      "Mecanismos de ruptura de sequía:",
      est
    )
    
    
  )
  
  dev.off()
  
  cat("[OK] Árbol exportado:", est, "\n")
}

# ==============================================================================

# 1️⃣1️⃣ CURVAS ROC

# ==============================================================================

png(
  
  filename = file.path(
    output_dir,
    "ROC_PRONOSEQ_V5.png"
  ),
  
  width = 2400,
  height = 900,
  res = 120
)

par(
  mfrow = c(1,3),
  mar = c(4,4,3,1)
)

for(est in estaciones){
  
  roc_obj <- resultados[[est]]$ROC
  
  auc_val <- round(
    as.numeric(resultados[[est]]$AUC),
    3
  )
  
  plot(
    roc_obj,
    main = paste("ROC:", est),
    col = "darkblue",
    lwd = 3
  )
  
  abline(
    a = 1,
    b = -1,
    lty = 2,
    col = "gray"
  )
  
  text(
    0.5,
    0.2,
    paste("AUC =", auc_val),
    cex = 1.2,
    font = 2
  )
}

dev.off()

# ==============================================================================

# 1️⃣2️⃣ EXPORTACIÓN FINAL DEL MODELO

# ==============================================================================


# ==============================================================================
# HINDCAST EXPORT
# ==============================================================================

cat("\nEXPORTANDO HINDCAST...\n")

fecha_inicio_hc <- as.Date("2017-12-29")

fecha_fin_hc <- as.Date("2023-02-02")

hindcast_metricas <- list()

for(est in estaciones){
  
  data_hc <- datos %>%
    
    filter(
      season == est,
      date >= fecha_inicio_hc,
      date <= fecha_fin_hc
    ) %>%
    
    select(
      date,
      PPT_GE30_T15,
      all_of(predictoras)
    ) %>%
    
    drop_na()
    
  cat("Hindcast filas:", est, "=", nrow(data_hc), "\n")
  
  if(nrow(data_hc) > 0){
    
    prob_hc <- predict(
      
      resultados[[est]]$modelo,
      
      newdata = data_hc,
      
      type = "prob"
      
    )[, "1"]
    
    threshold_hc <- resultados[[est]]$threshold
    
    pred_hc <- ifelse(
      prob_hc > threshold_hc,
      1,
      0
    )
    
    obs_hc <- as.numeric(
      as.character(data_hc$PPT_GE30_T15)
    )
    
    # ----------------------------------------------------------------------
    # EXPORTAR PROBABILIDADES HINDCAST
    # ----------------------------------------------------------------------
    
    tabla_hc <- tibble(
      
      date = data_hc$date,
      
      observado = obs_hc,
      
      probabilidad = prob_hc,
      
      prediccion = pred_hc
      
    )
    
    write.csv(
      
      tabla_hc,
      
      file.path(
        output_dir,
        paste0("Hindcast_", est, ".csv")
      ),
      
      row.names = FALSE
    )
    
    # ----------------------------------------------------------------------
    # MÉTRICAS HINDCAST
    # ----------------------------------------------------------------------
    
    met_hc <- metricas_binarias(
      obs_hc,
      pred_hc
    )
    
    hindcast_metricas[[est]] <- tibble(
      
      Estacion = est,
      
      HSS = met_hc$HSS,
      
      Sensitivity = met_hc$Sensitivity,
      
      Specificity = met_hc$Specificity,
      
      Precision = met_hc$Precision,
      
      Accuracy = met_hc$Accuracy
    )
  }
}

tabla_hindcast <- bind_rows(hindcast_metricas)

write.csv(
  
  tabla_hindcast,
  
  file.path(
    output_dir,
    "Resumen_Hindcast.csv"
  ),
  
  row.names = FALSE
)

print(tabla_hindcast)

saveRDS(
  
  list(
    
    
    modelos = map(resultados, "modelo"),
    
    thresholds = map(resultados, "threshold"),
    
    resumen = resumen_final,
    
    predictoras = predictoras
   
    
  ),
  
  file.path(
    output_dir,
    "RF_PRONOSEQ_V5_FINAL.rds"
  )
)

# ==============================================================================

# FINAL

# ==============================================================================

cat("\n")
cat(rep("=", 70), "\n")
cat("PRONOSEQ V5 FINALIZADO CORRECTAMENTE\n")
cat(rep("=", 70), "\n")

cat("\nResultados exportados en:\n")
cat(output_dir, "\n")

cat("\nFIN DEL PROCESO\n")
