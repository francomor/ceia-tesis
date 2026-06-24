# ==============================================================================
# PROYECTO: PRONOSEQ - Modelado de Precipitaciones (>30mm)
# INVESTIGADOR: Pablo Vazquez - INTA EEA Anguil
# ESTADO: Versión Final Organizada
# ==============================================================================

# 1️⃣ CAPÍTULO 1: Librerías y Configuración Inicial
# ------------------------------------------------------------------------------
library(randomForest)
library(tidyverse)
library(caret)
library(pROC)
library(rpart)
library(rpart.plot)
library(lubridate)



# 2️⃣ CAPÍTULO 2: Funciones Personalizadas (HSS y Visualización)
# ------------------------------------------------------------------------------

# Heidke Skill Score
HSS <- function(obs, pred) {
  obs <- factor(obs, levels = c(0, 1))
  pred <- factor(pred, levels = c(0, 1))
  conf <- table(obs, pred)
  TP <- conf[2,2]; TN <- conf[1,1]; FP <- conf[1,2]; FN <- conf[2,1]
  numerador <- 2 * (TP * TN - FP * FN)
  denominador <- (TP + FN) * (FN + TN) + (TP + FP) * (FP + TN)
  if (denominador == 0) return(0)
  return(numerador / denominador)
}

# Gráfico de Importancia Estándar
plot_imp <- function(modelo, titulo, color) {
  vi <- as.data.frame(importance(modelo))
  vi$Variable <- rownames(vi)
  vi <- vi %>% arrange(desc(MeanDecreaseGini)) %>% head(15)
  ggplot(vi, aes(x = reorder(Variable, MeanDecreaseGini), y = MeanDecreaseGini)) +
    geom_col(fill = color, width = 0.7) +
    coord_flip() + labs(title = titulo, x = "", y = "Gini Importance") +
    theme_minimal()
}

# 🔥 NUEVA FUNCIÓN: Optimización de threshold
opt_threshold <- function(obs, prob, metric = "HSS") {
  
  thresholds <- seq(0.05, 0.5, by = 0.01)
  scores <- c()
  
  for(t in thresholds){
    
    pred <- ifelse(prob > t, 1, 0)
    
    if(metric == "HSS"){
      score <- HSS(obs, pred)
    }
    
    if(metric == "F1"){
      TP <- sum(pred == 1 & obs == 1)
      FP <- sum(pred == 1 & obs == 0)
      FN <- sum(pred == 0 & obs == 1)
      
      precision <- ifelse((TP+FP)==0, NA, TP/(TP+FP))
      recall    <- ifelse((TP+FN)==0, NA, TP/(TP+FN))
      
      score <- ifelse(is.na(precision) | is.na(recall) | (precision+recall)==0,
                      NA,
                      2 * precision * recall / (precision + recall))
    }
    
    scores <- c(scores, score)
  }
  
  best_t <- thresholds[which.max(scores)]
  
  return(list(threshold = best_t, score = max(scores, na.rm = TRUE)))
}


# 3️⃣ CAPÍTULO 3: Carga y Pre-procesamiento de Datos
# ------------------------------------------------------------------------------
datos <- read.csv("PRONOSEQ_dataset_PICO.csv")
datos$PPT_GE30_T15 <- as.factor(datos$PPT_GE30_T15)   #-------------------Variable objetivo
datos$date <- as.Date(datos$date)
datos$mes <- as.numeric(format(datos$date, "%m"))

# Creación de Estaciones (NDJF, MAMJ, JASO)
datos <- datos %>%
  mutate(season = case_when(
    mes %in% c(11, 12, 1, 2) ~ "NDJF",
    mes %in% c(3, 4, 5, 6)   ~ "MAMJ",
    mes %in% c(7, 8, 9, 10)  ~ "JASO",
    TRUE ~ NA_character_
  )) %>% filter(!is.na(season))

# 4️⃣ CAPÍTULO 4: Definición de Predictores            #---------------Variables predictoras
# ------------------------------------------------------------------------------
predictoras <- c(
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

# 5️⃣ CAPÍTULO 5: Entrenamiento del Bosque (Loop Estacional)se definiero 800 bosques
# ------------------------------------------------------------------------------
resultados <- list()
estaciones <- unique(datos$season)

for(est in estaciones){
  cat("Entrenando modelo para:", est, "...\n")
  data_est <- datos[datos$season == est, ]
  set.seed(123)
  train_index <- createDataPartition(data_est$PPT_GE30_T15, p = 0.7, list = FALSE)  #-------------------Variable objetivo
  train <- data_est[train_index, ]; test <- data_est[-train_index, ]
  
  modelo <- randomForest(formula = as.formula(paste("PPT_GE30_T15 ~", 
                                                    paste(predictoras, collapse = "+"))),
                         data = train, ntree = 800, importance = TRUE) 
  
  prob <- predict(modelo, newdata = test, type = "prob")[,2]
  
  # 🔥 calcular threshold óptimo
  opt <- opt_threshold(
    obs  = as.numeric(as.character(test$PPT_GE30_T15)),
    prob = prob,
    metric = "HSS"
  )
  
  t_opt <- opt$threshold
  
  # usar threshold óptimo
  pred_opt <- ifelse(prob > t_opt, 1, 0)
  resultados[[est]] <- list(
    obs = test$PPT_GE30_T15,
    prob = prob,
    modelo = modelo,
    threshold = t_opt,   # 👈 NUEVO
    ROC = roc(test$PPT_GE30_T15, prob, quiet=T),
    AUC = auc(roc(test$PPT_GE30_T15, prob, quiet=T)),
    Brier = mean((prob - as.numeric(as.character(test$PPT_GE30_T15)))^2),
    HSS = HSS(test$PPT_GE30_T15, pred_opt)
  )
}

# ==============================================================================
# GUARDAR MODELOS ENTRENADOS (COLECCIÓN DE ÁRBOLES)
# ==============================================================================

saveRDS(resultados$NDJF$modelo,
        "D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/RF_ppt305t15_PICO_NDJF.rds")

saveRDS(resultados$MAMJ$modelo,
        "D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/RF_ppt30t15_PICO_MAMJ.rds")

saveRDS(resultados$JASO$modelo,
        "D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/RF_ppt30t15_PICO_JASO.rds")


#=============================================================================
# Guardar los tres modelos juntos en un solo archivo (recomendado)
#=============================================================================

modelos_PICO <- list(
  NDJF = resultados$NDJF$modelo,
  MAMJ = resultados$MAMJ$modelo,
  JASO = resultados$JASO$modelo
)

saveRDS(modelos_PICO,
        "D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/RF_ppt30t15_PICO_PRONOSEQ.rds")

#=============================================================================
# Guardar las variables predictoras
#=============================================================================

saveRDS(list(
  modelos = modelos_PICO,
  variables = predictoras
),
"D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/RF_ppt30t15_PICO_PRONOSEQ_vpredict.rds")



#------------------------------------------------MAMJ-------------------------------------------------

# 6️⃣ CAPÍTULO 6: Análisis de Explicabilidad (XAI)
# ------------------------------------------------------------------------------
# Radiografía de un árbol específico (el 50 de los 800 definidos)
 arbol_50 <- randomForest::getTree(resultados$MAMJ$modelo, k = 50, labelVar = TRUE)


# 7️⃣ CAPÍTULO 7: Análisis de Mecanismos (Árboles de Decisión)
# ------------------------------------------------------------------------------
data_ndjf <- datos %>% filter(season == "MAMJ")
arbol_completo <- rpart(PPT_GE30_T15 ~ ., 
                        data = data_ndjf[, c("PPT_GE30_T15", predictoras)],
                        method = "class", control = rpart.control(cp = 0, minsplit = 2, maxdepth = 6))

# Imprimir las reglas del árbol en formato texto
rpart.rules(arbol_completo, cover = TRUE, roundint = FALSE)

library(dplyr)
library(rpart)
library(rpart.plot)

for(est in estaciones) {
  
  cat("\n", rep("=", 60), "\n")
  cat("   REGLAS DE MECANISMOS FÍSICOS - ESTACIÓN:", est, "\n")
  cat(rep("=", 60), "\n")
  
  # 1. Filtrar y Renombrar para que la regla sea legible
  datos_est <- datos %>% 
    filter(season == est) %>%
    mutate(Evento = ifelse(PPT_GE30_T15 == 1, "Lluvia >30mm", "Seco"))
  
  # 2. Entrenar el árbol con la nueva variable 'Evento'
  fit_mecanismos <- rpart(
    formula = as.formula(paste("Evento ~", paste(predictoras, collapse = "+"))),
    data = datos_est,
    method = "class",
    control = rpart.control(cp = 0.01, maxdepth = 4)
  )
  
  # 3. Imprimir reglas (Sin el argumento 'classes' que daba error)
  print(rpart.rules(fit_mecanismos, 
                    cover = TRUE, 
                    roundint = FALSE))
  
  cat("\n")
}


# 8️⃣ CAPÍTULO 9: Gráficos de Interacción y Mecanismos Físicos
# ------------------------------------------------------------------------------

# Árbol Detallado (Exportación)

png("D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/Arbol_ppt30t15_Mecanismos_MAMJ.png", width = 2400, height = 1600, res = 150)
prp(arbol_completo, 
    type = 4, 
    extra = 104, 
    box.palette = "RdBu",
    fallen.leaves = T,
    cex = 0.5,             # Al haber menos nodos, podés subir el tamaño de letra
    compress = T,           
    main = "Mecanismos de Decisión: MAMJ Niveles Principales",)
dev.off()

#-------------------------------------------------------JASO----------------------------------------------------------

# 6️⃣ CAPÍTULO 6: Análisis de Explicabilidad (XAI)
# ------------------------------------------------------------------------------
# Radiografía de un árbol específico (el 50 de los 800 definidos)
arbol_50 <- randomForest::getTree(resultados$JASO$modelo, k = 50, labelVar = TRUE)


# 7️⃣ CAPÍTULO 7: Análisis de Mecanismos (Árboles de Decisión)
# ------------------------------------------------------------------------------
data_ndjf <- datos %>% filter(season == "JASO")
arbol_completo <- rpart(PPT_GE30_T15 ~ ., 
                        data = data_ndjf[, c("PPT_GE30_T15", predictoras)],
                        method = "class", control = rpart.control(cp = 0, minsplit = 2, maxdepth = 6))

# Imprimir las reglas del árbol en formato texto
rpart.rules(arbol_completo, cover = TRUE, roundint = FALSE)

library(dplyr)
library(rpart)
library(rpart.plot)

for(est in estaciones) {
  
  cat("\n", rep("=", 60), "\n")
  cat("   REGLAS DE MECANISMOS FÍSICOS - ESTACIÓN:", est, "\n")
  cat(rep("=", 60), "\n")
  
  # 1. Filtrar y Renombrar para que la regla sea legible
  datos_est <- datos %>% 
    filter(season == est) %>%
    mutate(Evento = ifelse(PPT_GE30_T15 == 1, "Lluvia >30mm", "Seco"))
  
  # 2. Entrenar el árbol con la nueva variable 'Evento'
  fit_mecanismos <- rpart(
    formula = as.formula(paste("Evento ~", paste(predictoras, collapse = "+"))),
    data = datos_est,
    method = "class",
    control = rpart.control(cp = 0.01, maxdepth = 4)
  )
  
  # 3. Imprimir reglas (Sin el argumento 'classes' que daba error)
  print(rpart.rules(fit_mecanismos, 
                    cover = TRUE, 
                    roundint = FALSE))
  
  cat("\n")
}

# 8️⃣ CAPÍTULO 9: Gráficos de Interacción y Mecanismos Físicos)
# ------------------------------------------------------------------------------

# Árbol Detallado (Exportación)

png("D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/Arbol_ppt30t15_Mecanismos_JASO.png", width = 2400, height = 1600, res = 150)
prp(arbol_completo, 
    type = 4, 
    extra = 104, 
    box.palette = "RdBu",
    fallen.leaves = T,
    cex = 0.5,             # Al haber menos nodos, podés subir el tamaño de letra
    compress = T,           
    main = "Mecanismos de Decisión: JASO Niveles Principales",)
dev.off()


#-------------------------------------------------------NDJF----------------------------------------------------------

# 6️⃣ CAPÍTULO 6: Análisis de Explicabilidad (XAI)
# ------------------------------------------------------------------------------
# Radiografía de un árbol específico (el 50 de los 800 definidos)
arbol_50 <- randomForest::getTree(resultados$NDJF$modelo, k = 50, labelVar = TRUE)


# 7️⃣ CAPÍTULO 7: Análisis de Mecanismos (Árboles de Decisión)
# ------------------------------------------------------------------------------
data_ndjf <- datos %>% filter(season == "NDJF")
arbol_completo <- rpart(PPT_GE30_T15 ~ ., 
                        data = data_ndjf[, c("PPT_GE30_T15", predictoras)],
                        method = "class", control = rpart.control(cp = 0, minsplit = 2, maxdepth = 6))

# Imprimir las reglas del árbol en formato texto
rpart.rules(arbol_completo, cover = TRUE, roundint = FALSE)

library(dplyr)
library(rpart)
library(rpart.plot)

for(est in estaciones) {
  
  cat("\n", rep("=", 60), "\n")
  cat("   REGLAS DE MECANISMOS FÍSICOS - ESTACIÓN:", est, "\n")
  cat(rep("=", 60), "\n")
  
  # 1. Filtrar y Renombrar para que la regla sea legible
  datos_est <- datos %>% 
    filter(season == est) %>%
    mutate(Evento = ifelse(PPT_GE30_T15 == 1, "Lluvia >30mm", "Seco"))
  
  # 2. Entrenar el árbol con la nueva variable 'Evento'
  fit_mecanismos <- rpart(
    formula = as.formula(paste("Evento ~", paste(predictoras, collapse = "+"))),
    data = datos_est,
    method = "class",
    control = rpart.control(cp = 0.01, maxdepth = 4)
  )
  
  # 3. Imprimir reglas (Sin el argumento 'classes' que daba error)
  print(rpart.rules(fit_mecanismos, 
                    cover = TRUE, 
                    roundint = FALSE))
  
  cat("\n")
}

# 8️⃣ CAPÍTULO 9: Gráficos de Interacción y Mecanismos Físicos)
# ------------------------------------------------------------------------------

# Árbol Detallado (Exportación)

png("D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/Arbol_ppt30t15_Mecanismos_NDJF.png", width = 2400, height = 1600, res = 150)
prp(arbol_completo, 
    type = 4, 
    extra = 104, 
    box.palette = "RdBu",
    fallen.leaves = T,
    cex = 0.5,             # Al haber menos nodos, podés subir el tamaño de letra
    compress = T,           
    main = "Mecanismos de Decisión: NDJF Niveles Principales",)
dev.off()




# 9️⃣ CAPÍTULO 8: Generación de Gráficos de Validación (Performance)
# ------------------------------------------------------------------------------

# A) Curvas ROC 
# Abrir archivo PNG
png("D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/Resultados_ppt30t15_ROC_PRONOSEQ.png", width = 1200, height = 450, res = 110)

# Configurar panel: 1 fila, 3 columnas
par(mfrow = c(1, 3), mar = c(4.5, 4.5, 3, 1), oma = c(0, 0, 2, 0))

for(est in estaciones) {
  roc_obj <- resultados[[est]]$ROC
  auc_val <- round(as.numeric(resultados[[est]]$AUC), 3)
  
  plot(roc_obj, 
       main = paste("Curva ROC:", est), 
       col = "darkblue", lwd = 2.5)
  abline(a = 1, b = -1, lty = 2, col = "gray") # Referencia
  text(0.4, 0.2, paste("AUC =", auc_val), font = 2, cex = 1.2)
}

mtext("Capacidad Discriminativa (AUC) por Ventana Estacional", 
      outer = TRUE, side = 3, cex = 1.2, font = 2)
dev.off() # Guardar y cerrar


# B) Paneles de Importancia

png("D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/Resultados_ppt30t15_GINI_PRONOSEQ.png", width = 1200, height = 450, res = 110)

p_ndjf <- plot_imp(resultados$NDJF$modelo, "NDJF", "#E41A1C")
p_mamj <- plot_imp(resultados$MAMJ$modelo, "MAMJ", "#377EB8")
p_jaso <- plot_imp(resultados$JASO$modelo, "JASO", "#4DAF4A")
(p_ndjf | p_mamj | p_jaso)
dev.off() # Guardar y cerrar



# 🔟 CAPÍTULO 10: Exportación de Tablas Finales
# ------------------------------------------------------------------------------
resumen_final <- map_df(resultados, ~tibble(AUC=as.numeric(.x$AUC), Brier=.x$Brier, HSS=.x$HSS), .id="Estacion")
kable(resumen_final, format = "simple", caption = "Resumen de Desempeño PRONOSEQ")
write.csv(resumen_final, "D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/Table_1_ppt30t15_Model_Performance.csv", row.names = FALSE)


# ==============================================================================
# 1️⃣1️⃣ CAPÍTULO 11: Hindcasting Comparativo (SMN vs. PRONOSEQ)
# ==============================================================================

# 1. Corregir las fechas que quedaron en el año "00XX"
library(lubridate)

# Si el año es menor a 100, le sumamos 2000 años
datos <- datos %>%
  mutate(date = as.Date(ifelse(year(date) < 100, 
                               format(date, "20%y-%m-%d"), 
                               format(date, "%Y-%m-%d"))))

# 2. Verificación (Debería mostrar 2028, 2029, etc.)
cat("Nuevas fechas corregidas:\n")
print(tail(datos$date))

# 3. Recalcular el mes y la estación por si acaso se desajustaron
datos$mes <- as.numeric(format(datos$date, "%m"))
datos <- datos %>%
  mutate(season = case_when(
    mes %in% c(11, 12, 1, 2) ~ "NDJF",
    mes %in% c(3, 4, 5, 6)   ~ "MAMJ",
    mes %in% c(7, 8, 9, 10)  ~ "JASO",
    TRUE ~ NA_character_
  ))

# 1. Configuración del periodo de Hindcast
fecha_inicio_hc <- as.Date("2017-12-29")
fecha_fin_hc    <- as.Date("2023-02-02")

# Contenedor para métricas consolidadas
metricas_hindcast <- list()

cat("Iniciando validación cruzada para el periodo de Hindcast...\n")

for(est in estaciones) {
  
  # Filtramos el dataset original para el periodo y estación específica
  data_hc <- datos %>% 
    filter(season == est, 
           date >= fecha_inicio_hc, 
           date <= fecha_fin_hc)
  
  if(nrow(data_hc) > 0) {
    
    # A) Predicción de PRONOSEQ usando el modelo entrenado en el Cap 5
    
    prob_p <- predict(resultados[[est]]$modelo, newdata = data_hc, type = "prob")[,2]
    
    # 🔥 Calibración del threshold óptimo usando el test 70/30
    opt <- opt_threshold(
      obs  = as.numeric(as.character(resultados[[est]]$obs)),
      prob = resultados[[est]]$prob,
      metric = "HSS"   # podés cambiar a "F1" si querés
    )
    
    t_opt <- opt$threshold
    
    # Aplicar threshold óptimo
    pred_p <- ifelse(prob_p > t_opt, 1, 0)
    
    # B) Datos Reales y SMN (ya integrados en tu tabla)
    obs_real <- as.numeric(as.character(data_hc$PPT_GE30_T15))
    pred_smn <- as.numeric(as.character(data_hc$fcast_SMN_GE30_T15))
    
    # C) Cálculo de Skill Scores (HSS)
    hss_p   <- HSS(obs_real, pred_p)
    hss_smn <- HSS(obs_real, pred_smn)
    
    # D) Guardar métricas en una tabla
    metricas_hindcast[[est]] <- tibble(
      Estacion = est,
      Threshold_opt = round(t_opt, 3),
      Casos = nrow(data_hc),
      Eventos_Obs = sum(obs_real),
      HSS_PRONOSEQ = round(hss_p, 3),
      HSS_SMN = round(hss_smn, 3),
      Ganancia_Skill = round(hss_p - hss_smn, 3)
    )
    
    # E) Opcional: Guardar las probabilidades para un gráfico temporal posterior
    # (Esto permite contrastar la curva de probabilidad vs los mm del SMN)
  }
}

# 2. Mostrar Tabla Comparativa Final
tabla_final_hc <- bind_rows(metricas_hindcast)
print(kable(tabla_final_hc, format = "simple", 
            caption = "Contraste de Desempeño: PRONOSEQ (15d) vs SMN (5d)"))

# 3. Exportar para el informe de Tesis
write.csv(tabla_final_hc, "D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/Resultados_ppt30t15_Hindcasting_SMN_vs_PRONOSEQ.csv", row.names = FALSE)

cat("\n[PROCESO COMPLETADO]: Los resultados del hindcast han sido exportados.\n")

# ==============================================================================
# 1️⃣2️⃣ MATRIZ DE CONFUSIÓN POR ESTACIÓN (MODELO 70/30)
# ==============================================================================

library(caret)

conf_matrices <- list()

for(est in estaciones){
  
  cat("\n", rep("=", 50), "\n")
  cat("MATRIZ DE CONFUSIÓN - ESTACIÓN:", est, "\n")
  cat(rep("=", 50), "\n")
  
  obs  <- resultados[[est]]$obs
  prob <- resultados[[est]]$prob
  
  # Convertir probabilidades a clases
  t_opt <- resultados[[est]]$threshold
  pred <- ifelse(prob > t_opt, 1, 0)
  
  # Asegurar factores consistentes
  obs  <- factor(obs, levels = c(0,1))
  pred <- factor(pred, levels = c(0,1))
  
  cm <- confusionMatrix(pred, obs, positive = "1")
  
  print(cm)
  
  # Guardar
  conf_matrices[[est]] <- cm
}

metricas_cm <- map_df(names(conf_matrices), function(est){
  
  cm <- conf_matrices[[est]]
  t_opt <- resultados[[est]]$threshold
  
  tibble(
    Estacion = est,
    Threshold = round(t_opt, 3),
    Accuracy = cm$overall["Accuracy"],
    Kappa    = cm$overall["Kappa"],
    Sensitivity = cm$byClass["Sensitivity"],
    Specificity = cm$byClass["Specificity"]
  )
})

print(metricas_cm)

write.csv(metricas_cm,
          "D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/Matrices_confusion_ppt30t15_PRONOSEQ.csv",
          row.names = FALSE)


# ==============================================================================
# CONFIGURACIÓN INICIAL PARA OOB ERROR
# ==============================================================================
path_salidas <- "D:/Proyecto_PRONOSEQ_IS15d/data/SALIDAS R/"
estaciones <- c("NDJF", "MAMJ", "JASO")

# Inicializar listas para evitar el error "objeto no encontrado"
resultados_modelos <- list()
lista_oob <- list()

# ==============================================================================
# 7️⃣ CAPÍTULO 7: Análisis RANDOM FOREST (Loop de Entrenamiento y OOB)
# ==============================================================================

for (est in estaciones) {
  cat("\n", rep("=", 60), "\n")
  cat(" PROCESANDO ESTACIÓN:", est, "\n")
  cat(rep("=", 60), "\n")
  
  # 1. Filtrar datos de la estación actual
  data_est <- datos %>% filter(season == est)
  
  # A) Entrenamiento Random Forest (100% datos para OOB)
  set.seed(123)
  rf_mod <- randomForest(
    formula = as.formula(paste(
      "PPT_GE30_T15 ~", paste(predictoras, collapse = "+")
    )),
    data = data_est,
    ntree = 800,
    importance = TRUE,
    keep.forest = TRUE
  )
  # A) Entrenamiento Random Forest (100% datos para OOB)
  set.seed(123)
  rf_mod <- randomForest(
    formula = as.formula(paste(
      "PPT_GE30_T15 ~", paste(predictoras, collapse = "+")
    )),
    data = data_est,
    ntree = 800,
    importance = TRUE,
    keep.forest = TRUE
  )
  
  # =========================
  # B2) OOB con probabilidades (CORREGIDO)
  # =========================
  
  # Probabilidades OOB
  prob_oob <- rf_mod$votes[, "1"]
  
  # Observaciones reales
  obs_oob <- as.numeric(as.character(data_est$PPT_GE30_T15))
  
  # Threshold óptimo
  opt_oob <- opt_threshold(obs  = obs_oob,
                           prob = prob_oob,
                           metric = "HSS")
  
  t_oob <- opt_oob$threshold
  
  # Predicción binaria
  pred_oob <- ifelse(prob_oob > t_oob, 1, 0)
  
  # Matriz de confusión
  cm_oob <- caret::confusionMatrix(factor(pred_oob), factor(obs_oob), positive = "1")
  
  # Error global
  error_oob_global <- mean(pred_oob != obs_oob)
  
  # Guardamos en la lista (usaremos este objeto luego para la radiografía)
  resultados_modelos[[est]] <- rf_mod
  
  # B) Cálculo de Error Out-of-Bag (OOB)
  
  lista_oob[[est]] <- tibble(
    Estacion = est,
    N_Total = nrow(data_est),
    Threshold_OOB = round(t_oob, 3),
    Accuracy = cm_oob$overall["Accuracy"],
    Kappa    = cm_oob$overall["Kappa"],
    Sensitivity = cm_oob$byClass["Sensitivity"],
    Specificity = cm_oob$byClass["Specificity"],
    Error_Global_OOB_Perc = round(error_oob_global * 100, 2)
  )
  
  # C) Generación de Árbol de Mecanismos (rpart) y exportación PNG
  data_viz <- data_est %>%
    mutate(Target = ifelse(PPT_GE30_T15 == 1, "Evento >30mm", "seco"))
  
  arbol_mecanismo <- rpart(
    Target ~ .,
    data = data_viz[, c("Target", predictoras)],
    method = "class",
    control = rpart.control(cp = 0.01, maxdepth = 4)
  )
  
  # Guardar PNG (Ruta corregida: eliminamos el texto duplicado de la ruta)
  file_name_png <- paste0(path_salidas, "OOB_Arbol_Mecanismos_GE30_", est, ".png")
  png(file_name_png,
      width = 2000,
      height = 1200,
      res = 150)
  prp(
    arbol_mecanismo,
    type = 4,
    extra = 104,
    box.palette = "RdBu",
    main = paste("Mecanismos de Decisión:", est, "(Condición >30mm)"),
    fallen.leaves = TRUE,
    cex = 0.8,
    shadow.col = "gray"
  )
  dev.off()
  
  # D) Guardar reglas en archivo de texto (Ruta corregida)
  reglas_txt <- capture.output(print(rpart.rules(
    arbol_mecanismo, cover = TRUE, roundint = FALSE
  )))
  writeLines(reglas_txt,
             paste0(path_salidas, "OOB_Reglas_Texto_", est, ".txt"))
  
  cat("[OK]: Entrenamiento y Árbol completados para", est, "\n")
}

# ==============================================================================
# 6️⃣ CAPÍTULO 6: Análisis de Explicabilidad (Radiografía Árbol 50)
# ==============================================================================
# Ahora que resultados_modelos existe, corremos la radiografía

for (est in estaciones) {
  cat("\n", rep("-", 60), "\n")
  cat(" RADIOGRAFÍA DEL ÁRBOL 50 - ESTACIÓN:", est, "\n")
  
  arbol_especifico <- randomForest::getTree(resultados_modelos[[est]], k = 50, labelVar = TRUE)
  
  print(head(arbol_especifico, 5)) # Solo mostramos los primeros 5 para no llenar la consola
  
  nombre_csv <- paste0(path_salidas, "OOB_Radiografia_Arbol50_", est, ".csv")
  write.csv(arbol_especifico, nombre_csv, row.names = FALSE)
}

# ==============================================================================
# EXPORTACIÓN FINAL DE TABLAS Y MODELO MAESTRO
# ==============================================================================

# 1. Exportar Tabla OOB
tabla_oob_final <- bind_rows(lista_oob)
write.csv(
  tabla_oob_final,
  paste0(path_salidas, "OOB_Tabla_Error_GE30_PRONOSEQ.csv"),
  row.names = FALSE
)

# 2. Guardar el objeto RDS maestro para uso futuro
saveRDS(
  list(modelos = resultados_modelos, variables = predictoras),
  paste0(path_salidas, "OOB_MODELO_MAESTRO_GE30_PRONOSEQ.rds")
)

cat("\n--- TABLA DE ERROR OUT-OF-BAG (VALIDACIÓN INTERNA) ---\n")
print(as.data.frame(tabla_oob_final))

cat("\n[PROCESO FINALIZADO]: Todos los archivos han sido generados en:",
    path_salidas,
    "\n")








