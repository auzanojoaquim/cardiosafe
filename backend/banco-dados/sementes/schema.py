-- =============================================
-- SISTEMA COMPLETO CARDIOSAFE
-- =============================================

-- Configurações iniciais
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "postgis";

-- Tabela de configurações do sistema
CREATE TABLE configuracoes_sistema (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    chave VARCHAR(100) UNIQUE NOT NULL,
    valor TEXT NOT NULL,
    tipo VARCHAR(50) NOT NULL,
    descricao TEXT,
    categoria VARCHAR(50),
    editavel BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Usuários do sistema
CREATE TABLE usuarios (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    senha_hash VARCHAR(255) NOT NULL,
    nome_completo VARCHAR(150) NOT NULL,
    nome_apresentacao VARCHAR(100),
    data_nascimento DATE,
    genero VARCHAR(20) CHECK (genero IN ('masculino', 'feminino', 'nao_informado', 'outro')),
    telefone_principal VARCHAR(20),
    telefone_secundario VARCHAR(20),
    cpf VARCHAR(14) UNIQUE,
    foto_perfil_url TEXT,
    
    -- Endereço
    cep VARCHAR(10),
    logradouro VARCHAR(200),
    numero VARCHAR(20),
    complemento VARCHAR(100),
    bairro VARCHAR(100),
    cidade VARCHAR(100),
    estado VARCHAR(2),
    pais VARCHAR(50) DEFAULT 'Brasil',
    
    -- Preferências
    idioma VARCHAR(10) DEFAULT 'pt-BR',
    fuso_horario VARCHAR(50) DEFAULT 'America/Sao_Paulo',
    tema VARCHAR(20) DEFAULT 'claro',
    notificacoes_email BOOLEAN DEFAULT TRUE,
    notificacoes_push BOOLEAN DEFAULT TRUE,
    notificacoes_sms BOOLEAN DEFAULT FALSE,
    
    -- Status
    ativo BOOLEAN DEFAULT TRUE,
    verificado BOOLEAN DEFAULT FALSE,
    tipo_conta VARCHAR(20) DEFAULT 'paciente' CHECK (tipo_conta IN ('paciente', 'familiar', 'profissional', 'administrador')),
    nivel_acesso INTEGER DEFAULT 1,
    
    -- Auditoria
    data_ultimo_login TIMESTAMP,
    data_ultima_atividade TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Índices
    CONSTRAINT email_valido CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
);

-- Perfil de saúde completo
CREATE TABLE perfis_saude (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID UNIQUE REFERENCES usuarios(id) ON DELETE CASCADE,
    
    -- Dados antropométricos
    altura_cm DECIMAL(5,2),
    peso_kg DECIMAL(5,2),
    imc DECIMAL(4,2),
    circunferencia_abdominal_cm DECIMAL(5,2),
    tipo_corporal VARCHAR(30),
    
    -- Histórico familiar
    historico_familiar_hipertensao BOOLEAN DEFAULT FALSE,
    historico_familiar_diabetes BOOLEAN DEFAULT FALSE,
    historico_familiar_doencas_cardiovasculares BOOLEAN DEFAULT FALSE,
    historico_familiar_avc BOOLEAN DEFAULT FALSE,
    historico_familiar_cancer BOOLEAN DEFAULT FALSE,
    detalhes_historico_familiar TEXT,
    
    -- Hábitos de vida
    tabagismo_status VARCHAR(30) CHECK (tabagismo_status IN ('nunca_fumou', 'ex_fumante', 'fumante_ocasional', 'fumante_frequente')),
    anos_tabagismo INTEGER,
    cigarros_por_dia INTEGER,
    data_parada DATE,
    
    consumo_alcool VARCHAR(30) CHECK (consumo_alcool IN ('nunca', 'social_ocasional', 'moderado', 'frequente', 'excessivo')),
    copos_por_semana INTEGER,
    
    atividade_fisica VARCHAR(30) CHECK (atividade_fisica IN ('sedentario', 'leve', 'moderado', 'ativo', 'atleta')),
    horas_exercicio_semana DECIMAL(4,2),
    tipo_exercicios TEXT,
    
    -- Sono
    horas_sono_diarias DECIMAL(4,2),
    qualidade_sono VARCHAR(20) CHECK (qualidade_sono IN ('pessima', 'ruim', 'regular', 'boa', 'excelente')),
    apneia_sono_suspeita BOOLEAN DEFAULT FALSE,
    
    -- Alimentação
    dieta_tipo VARCHAR(50),
    consumo_sal VARCHAR(20) CHECK (consumo_sal IN ('baixo', 'moderado', 'alto', 'muito_alto')),
    consumo_acucar VARCHAR(20) CHECK (consumo_acucar IN ('baixo', 'moderado', 'alto', 'muito_alto')),
    consumo_gordura VARCHAR(20) CHECK (consumo_gordura IN ('baixo', 'moderado', 'alto', 'muito_alto')),
    consumo_frutas_legumes VARCHAR(20) CHECK (consumo_frutas_legumes IN ('baixo', 'moderado', 'alto', 'muito_alto')),
    
    -- Saúde mental
    nivel_estresse VARCHAR(20) CHECK (nivel_estresse IN ('baixo', 'moderado', 'alto', 'muito_alto')),
    ansiedade_frequencia VARCHAR(20) CHECK (ansiedade_frequencia IN ('nunca', 'rara', 'ocasional', 'frequente', 'constante')),
    depressao_historico BOOLEAN DEFAULT FALSE,
    
    -- Doenças pré-existentes
    hipertensao_diagnosticada BOOLEAN DEFAULT FALSE,
    diabetes_diagnosticada BOOLEAN DEFAULT FALSE,
    dislipidemia_diagnosticada BOOLEAN DEFAULT FALSE,
    asma_diagnosticada BOOLEAN DEFAULT FALSE,
    dpoc_diagnosticada BOOLEAN DEFAULT FALSE,
    doenca_renal_cronica BOOLEAN DEFAULT FALSE,
    tireoide_problemas BOOLEAN DEFAULT FALSE,
    outras_doencas TEXT,
    
    -- Cirurgias e hospitalizações
    cirurgias_previas TEXT,
    hospitalizacoes_ultimos_5_anos INTEGER DEFAULT 0,
    
    -- Alergias
    alergias_medicamentos TEXT,
    alergias_alimentos TEXT,
    alergias_outros TEXT,
    
    -- Vacinação
    vacina_gripe_ultimo_ano BOOLEAN DEFAULT FALSE,
    outras_vacinas TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de condições/diagnósticos
CREATE TABLE condicoes_diagnosticos (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    tipo_condicao VARCHAR(50) NOT NULL,
    codigo_cid VARCHAR(10),
    nome_condicao VARCHAR(200) NOT NULL,
    data_diagnostico DATE,
    diagnostico_por_profissional BOOLEAN DEFAULT TRUE,
    nome_profissional VARCHAR(150),
    especialidade_profissional VARCHAR(100),
    instituicao_diagnostico VARCHAR(200),
    
    -- Status e controle
    condicao_ativa BOOLEAN DEFAULT TRUE,
    gravidade VARCHAR(30) CHECK (gravidade IN ('leve', 'moderada', 'grave', 'muito_grave')),
    em_tratamento BOOLEAN DEFAULT FALSE,
    controlada BOOLEAN DEFAULT FALSE,
    data_controle DATE,
    
    -- Detalhes específicos
    detalhes_sintomas TEXT,
    exames_realizados TEXT,
    resultado_exames TEXT,
    observacoes TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de medições de saúde
CREATE TABLE medicoes_saude (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    sessao_medicao_id UUID, -- Para agrupar múltiplas medições em uma sessão
    tipo_medicao VARCHAR(50) NOT NULL,
    dispositivo_origem VARCHAR(100), -- Ex: "Omron HEM-7320", "App Mobile"
    
    -- Pressão arterial
    pressao_sistolica INTEGER CHECK (pressao_sistolica BETWEEN 50 AND 300),
    pressao_diastolica INTEGER CHECK (pressao_diastolica BETWEEN 30 AND 200),
    pressao_media INTEGER,
    pressao_pulso INTEGER,
    classificacao_pressao VARCHAR(50),
    
    -- Glicemia
    glicemia_jejum_mg_dl INTEGER CHECK (glicemia_jejum_mg_dl BETWEEN 20 AND 500),
    glicemia_pos_prandial_mg_dl INTEGER CHECK (glicemia_pos_prandial_mg_dl BETWEEN 20 AND 500),
    glicemia_aleatoria_mg_dl INTEGER CHECK (glicemia_aleatoria_mg_dl BETWEEN 20 AND 500),
    hba1c_percentual DECIMAL(4,2),
    
    -- Perfil lipídico
    colesterol_total_mg_dl INTEGER CHECK (colesterol_total_mg_dl BETWEEN 100 AND 500),
    colesterol_ldl_mg_dl INTEGER CHECK (colesterol_ldl_mg_dl BETWEEN 50 AND 400),
    colesterol_hdl_mg_dl INTEGER CHECK (colesterol_hdl_mg_dl BETWEEN 20 AND 150),
    triglicerideos_mg_dl INTEGER CHECK (triglicerideos_mg_dl BETWEEN 30 AND 1000),
    relacao_colesterol_total_hdl DECIMAL(4,2),
    
    -- Cardíaco
    frequencia_cardiaca_bpm INTEGER CHECK (frequencia_cardiaca_bpm BETWEEN 30 AND 250),
    ritmo_cardiaco VARCHAR(30),
    variabilidade_frequencia_cardiaca INTEGER,
    pressao_arterial_media INTEGER,
    
    -- Respiratório
    saturacao_oxigenio_percentual DECIMAL(4,1) CHECK (saturacao_oxigenio_percentual BETWEEN 70 AND 100),
    frequencia_respiratoria_rpm INTEGER CHECK (frequencia_respiratoria_rpm BETWEEN 5 AND 60),
    pico_fluxo_expiratorio_l_min INTEGER,
    
    -- Antropométricos
    peso_kg DECIMAL(5,2) CHECK (peso_kg BETWEEN 20 AND 300),
    altura_cm DECIMAL(5,2) CHECK (altura_cm BETWEEN 100 AND 250),
    imc DECIMAL(5,2),
    circunferencia_abdominal_cm DECIMAL(5,2),
    percentual_gordura_corporal DECIMAL(4,2),
    massa_muscular_kg DECIMAL(5,2),
    
    -- Outros parâmetros
    temperatura_celsius DECIMAL(4,2) CHECK (temperatura_celsius BETWEEN 35 AND 42),
    glicose_cetona_mmol_l DECIMAL(4,2),
    acido_urico_mg_dl DECIMAL(5,2),
    creatinina_mg_dl DECIMAL(4,2),
    
    -- Sintomas e contexto
    sintomas_presentes TEXT,
    sintomas_severidade VARCHAR(20),
    contexto_medicao VARCHAR(100), -- Ex: "repouso", "apos_exercicio", "pos_refeicao"
    posicao_corporal VARCHAR(30), -- Ex: "sentado", "deitado", "em_pe"
    braco_utilizado VARCHAR(10), -- "esquerdo", "direito"
    
    -- Localização
    latitude DECIMAL(10,8),
    longitude DECIMAL(11,8),
    altitude DECIMAL(7,2),
    localizacao_descricao TEXT,
    
    -- Metadados
    data_hora_medicao TIMESTAMP NOT NULL,
    duracao_medicao_segundos INTEGER,
    confianca_medicao VARCHAR(20) CHECK (confianca_medicao IN ('baixa', 'media', 'alta', 'muito_alta')),
    observacoes TEXT,
    anexos_urls TEXT[], -- URLs de fotos/arquivos relacionados
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Índices compostos
    INDEX idx_medicoes_usuario_tipo_data (usuario_id, tipo_medicao, data_hora_medicao DESC)
);

-- Tabela de medicamentos
CREATE TABLE medicamentos (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    nome_medicamento VARCHAR(200) NOT NULL,
    nome_generico VARCHAR(200),
    principio_ativo VARCHAR(200),
    concentracao VARCHAR(100),
    forma_farmaceutica VARCHAR(50),
    laboratorio VARCHAR(150),
    codigo_barras VARCHAR(50),
    
    -- Prescrição
    dosagem VARCHAR(100) NOT NULL,
    via_administracao VARCHAR(50) CHECK (via_administracao IN ('oral', 'sublingual', 'topica', 'inalatoria', 'injetavel', 'retal', 'vaginal')),
    frequencia_diaria INTEGER,
    horarios_administracao TIME[],
    duracao_tratamento_dias INTEGER,
    data_inicio DATE NOT NULL,
    data_termino DATE,
    motivo_prescricao TEXT,
    
    -- Controle
    estoque_atual INTEGER DEFAULT 0,
    estoque_minimo INTEGER DEFAULT 5,
    local_armazenamento VARCHAR(100),
    necessidade_receita BOOLEAN DEFAULT TRUE,
    
    -- Status
    ativo BOOLEAN DEFAULT TRUE,
    em_uso BOOLEAN DEFAULT TRUE,
    data_ultima_administracao TIMESTAMP,
    proxima_administracao TIMESTAMP,
    
    -- Interações
    interacoes_medicamentosas TEXT[],
    precaucoes TEXT,
    efeitos_colaterais TEXT,
    
    -- Profissional
    prescrito_por VARCHAR(150),
    crm_coren VARCHAR(30),
    contato_prescritor VARCHAR(100),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de registro de administração de medicamentos
CREATE TABLE registros_medicacao (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    medicamento_id UUID REFERENCES medicamentos(id) ON DELETE CASCADE,
    
    -- Administração
    data_hora_administracao TIMESTAMP NOT NULL,
    dose_administrada VARCHAR(100),
    via_administracao VARCHAR(50),
    administrado_por VARCHAR(100), -- "usuario", "familiar", "cuidador"
    
    -- Controle
    horario_planejado TIME,
    atraso_minutos INTEGER,
    dose_omitida BOOLEAN DEFAULT FALSE,
    motivo_omissao TEXT,
    
    -- Observações
    efeitos_observados TEXT,
    efeitos_adversos TEXT,
    observacoes TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de consultas médicas
CREATE TABLE consultas_medicas (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    
    -- Profissional
    nome_profissional VARCHAR(150) NOT NULL,
    especialidade VARCHAR(100) NOT NULL,
    crm_coren VARCHAR(30),
    instituicao VARCHAR(200),
    contato_instituicao VARCHAR(100),
    
    -- Agenda
    data_hora_consulta TIMESTAMP NOT NULL,
    duracao_prevista_minutos INTEGER DEFAULT 30,
    tipo_consulta VARCHAR(50) CHECK (tipo_consulta IN ('presencial', 'telemedicina', 'domiciliar', 'emergencia')),
    local_consulta TEXT,
    link_telemedicina TEXT,
    
    -- Status
    status VARCHAR(30) DEFAULT 'agendada' CHECK (status IN ('agendada', 'confirmada', 'realizada', 'cancelada', 'remarcada', 'ausente')),
    data_hora_confirmacao TIMESTAMP,
    data_hora_realizacao TIMESTAMP,
    motivo_cancelamento TEXT,
    
    -- Preparação
    preparativos TEXT,
    exames_solicitados TEXT,
    exames_levar TEXT,
    
    -- Resultados
    diagnostico_principal TEXT,
    diagnosticos_secundarios TEXT,
    conduta_adotada TEXT,
    exames_solicitados_pos TEXT,
    retorno_data DATE,
    observacoes TEXT,
    receita_medica TEXT,
    atestado_medico TEXT,
    
    -- Acompanhamento
    sintomas_relatados TEXT,
    medicamentos_prescritos TEXT,
    recomendacoes TEXT,
    satisfacao_atendimento INTEGER CHECK (satisfacao_atendimento BETWEEN 1 AND 5),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de exames e resultados
CREATE TABLE exames_resultados (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    consulta_id UUID REFERENCES consultas_medicas(id),
    
    -- Identificação
    tipo_exame VARCHAR(150) NOT NULL,
    nome_exame VARCHAR(200) NOT NULL,
    codigo_tuss VARCHAR(20),
    laboratorio_clinico VARCHAR(200),
    
    -- Solicitação
    data_solicitacao DATE,
    solicitado_por VARCHAR(150),
    motivo_solicitacao TEXT,
    
    -- Realização
    data_realizacao DATE,
    local_realizacao VARCHAR(200),
    profissional_realizacao VARCHAR(150),
    
    -- Resultados
    data_resultado DATE,
    resultado_valor TEXT,
    resultado_unidade VARCHAR(50),
    resultado_valor_referencia TEXT,
    resultado_interpretacao TEXT,
    resultado_classificacao VARCHAR(50) CHECK (resultado_classificacao IN ('normal', 'alterado', 'critico', 'inconclusivo')),
    resultado_observacoes TEXT,
    
    -- Anexos
    arquivo_resultado_url TEXT,
    laudo_medico_url TEXT,
    imagens_urls TEXT[],
    
    -- Status
    status VARCHAR(30) DEFAULT 'solicitado' CHECK (status IN ('solicitado', 'agendado', 'realizado', 'resultado_disponivel', 'arquivado')),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de modelos de aprendizado de máquina
CREATE TABLE modelos_aprendizado_maquina (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    nome_modelo VARCHAR(100) NOT NULL,
    versao_modelo VARCHAR(20) NOT NULL,
    tipo_modelo VARCHAR(50) NOT NULL, -- "classificacao", "regressao", "clusterizacao"
    algoritmo_principal VARCHAR(100) NOT NULL,
    
    -- Treinamento
    dataset_treinamento VARCHAR(200),
    tamanho_dataset_treinamento INTEGER,
    data_treinamento DATE NOT NULL,
    duracao_treinamento_segundos INTEGER,
    parametros_treinamento JSONB,
    
    -- Performance
    acuracia_treinamento DECIMAL(5,4),
    acuracia_validacao DECIMAL(5,4),
    acuracia_teste DECIMAL(5,4),
    precisao DECIMAL(5,4),
    recall DECIMAL(5,4),
    f1_score DECIMAL(5,4),
    auc_roc DECIMAL(5,4),
    matriz_confusao JSONB,
    metricas_adicionais JSONB,
    
    -- Características
    features_utilizadas TEXT[],
    importancia_features JSONB,
    limiar_decision DECIMAL(5,4),
    
    -- Arquivos
    arquivo_modelo_path VARCHAR(500) NOT NULL,
    arquivo_preprocessador_path VARCHAR(500),
    arquivo_encoder_path VARCHAR(500),
    
    -- Status
    status VARCHAR(30) DEFAULT 'treinado' CHECK (status IN ('treinando', 'treinado', 'validado', 'produção', 'arquivado', 'depreciado')),
    modelo_producao BOOLEAN DEFAULT FALSE,
    
    -- Metadados
    descricao_modelo TEXT,
    limitacoes_modelo TEXT,
    recomendacoes_uso TEXT,
    versao_api_compativel VARCHAR(20),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(nome_modelo, versao_modelo)
);

-- Tabela de previsões e análises
CREATE TABLE previsoes_analises (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    modelo_id UUID REFERENCES modelos_aprendizado_maquina(id),
    
    -- Contexto
    tipo_analise VARCHAR(50) NOT NULL, -- "risco_cardiovascular", "risco_diabetes", "predicao_pressao"
    data_hora_analise TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    dados_entrada JSONB NOT NULL,
    
    -- Resultados
    resultado_bruto JSONB,
    pontuacao_risco DECIMAL(5,4),
    classificacao_risco VARCHAR(50) CHECK (classificacao_risco IN ('muito_baixo', 'baixo', 'moderado', 'alto', 'muito_alto', 'critico')),
    probabilidade_positiva DECIMAL(5,4),
    intervalo_confianca_inferior DECIMAL(5,4),
    intervalo_confianca_superior DECIMAL(5,4),
    
    -- Explicabilidade
    fatores_contribuintes JSONB,
    importancia_features JSONB,
    explicacao_resultado TEXT,
    
    -- Recomendações
    recomendacoes_imediatas TEXT[],
    recomendacoes_longo_prazo TEXT[],
    acoes_sugeridas TEXT[],
    
    -- Alertas
    alerta_gerado BOOLEAN DEFAULT FALSE,
    nivel_alerta VARCHAR(30),
    mensagem_alerta TEXT,
    
    -- Validação
    validado_por_profissional BOOLEAN DEFAULT FALSE,
    profissional_validacao VARCHAR(150),
    data_validacao DATE,
    observacoes_validacao TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de recomendações personalizadas
CREATE TABLE recomendacoes_personalizadas (
    id UUID PRIMARY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    
    -- Conteúdo
    titulo VARCHAR(200) NOT NULL,
    descricao TEXT NOT NULL,
    categoria VARCHAR(50) NOT NULL CHECK (categoria IN ('alimentacao', 'exercicio', 'medicacao', 'monitoramento', 'consulta', 'exame', 'estilo_vida', 'emergencia')),
    subcategoria VARCHAR(50),
    
    -- Prioridade e tempo
    prioridade VARCHAR(20) NOT NULL CHECK (prioridade IN ('baixa', 'media', 'alta', 'urgente')),
    data_criacao DATE DEFAULT CURRENT_DATE,
    data_validade DATE,
    data_limite DATE,
    frequencia_repeticao VARCHAR(30), -- "diaria", "semanal", "mensal", "unica"
    
    -- Ação
    acao_requerida BOOLEAN DEFAULT TRUE,
    tipo_acao VARCHAR(50),
    detalhes_acao TEXT,
    recursos_necessarios TEXT[],
    duracao_estimada_minutos INTEGER,
    
    -- Base da recomendação
    fonte_recomendacao VARCHAR(50) CHECK (fonte_recomendacao IN ('sistema', 'profissional', 'algoritmo_ia', 'protocolo_clinico')),
    modelo_origem UUID REFERENCES modelos_aprendizado_maquina(id),
    evidencia_cientifica TEXT[],
    forca_recomendacao VARCHAR(20) CHECK (forca_recomendacao IN ('fraca', 'moderada', 'forte')),
    
    -- Status
    status VARCHAR(30) DEFAULT 'pendente' CHECK (status IN ('pendente', 'em_andamento', 'concluida', 'cancelada', 'adiada', 'ignorada')),
    data_conclusao DATE,
    motivo_cancelamento TEXT,
    
    -- Feedback
    dificuldade_execucao VARCHAR(20) CHECK (dificuldade_execucao IN ('muito_facil', 'facil', 'moderada', 'dificil', 'muito_dificil')),
    satisfacao_usuario INTEGER CHECK (satisfacao_usuario BETWEEN 1 AND 5),
    feedback_usuario TEXT,
    eficacia_percebida INTEGER CHECK (eficacia_percebida BETWEEN 1 AND 5),
    
    -- Engajamento
    lembretes_enviados INTEGER DEFAULT 0,
    data_ultimo_lembrete TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de alertas e notificações
CREATE TABLE alertas_notificacoes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    
    -- Conteúdo
    tipo_alerta VARCHAR(50) NOT NULL CHECK (tipo_alerta IN ('medicao', 'medicamento', 'consulta', 'exame', 'risco', 'sistema', 'informacao')),
    codigo_alerta VARCHAR(50),
    titulo VARCHAR(200) NOT NULL,
    mensagem TEXT NOT NULL,
    mensagem_detalhada TEXT,
    
    -- Nível e prioridade
    nivel VARCHAR(30) NOT NULL CHECK (nivel IN ('informacao', 'atencao', 'moderado', 'alto', 'critico', 'emergencia')),
    prioridade VARCHAR(20) CHECK (prioridade IN ('baixa', 'media', 'alta', 'urgente')),
    
    -- Origem
    origem_alerta VARCHAR(100),
    dados_origem JSONB,
    regra_acionamento TEXT,
    
    -- Tempo
    data_hora_criacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    data_hora_disparo TIMESTAMP,
    data_hora_expiracao TIMESTAMP,
    
    -- Status
    status VARCHAR(30) DEFAULT 'ativo' CHECK (status IN ('pendente', 'ativo', 'visualizado', 'confirmado', 'resolvido', 'expirado', 'cancelado')),
    data_hora_visualizacao TIMESTAMP,
    data_hora_confirmacao TIMESTAMP,
    data_hora_resolucao TIMESTAMP,
    resolvido_por VARCHAR(100),
    metodo_resolucao TEXT,
    
    -- Ações
    acoes_disponiveis JSONB,
    acao_realizada VARCHAR(50),
    dados_acao JSONB,
    
    -- Encaminhamento
    encaminhado_para VARCHAR(200),
    data_hora_encaminhamento TIMESTAMP,
    resposta_encaminhamento TEXT,
    
    -- Auditoria
    tentativas_envio INTEGER DEFAULT 0,
    canais_utilizados TEXT[], -- "email", "push", "sms", "whatsapp"
    erro_envio TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de metas de saúde
CREATE TABLE metas_saude (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    
    -- Definição
    tipo_meta VARCHAR(50) NOT NULL CHECK (tipo_meta IN ('pressao_arterial', 'glicemia', 'peso', 'exercicio', 'alimentacao', 'medicacao', 'sono', 'estresse')),
    nome_meta VARCHAR(200) NOT NULL,
    descricao_meta TEXT,
    
    -- Objetivos
    valor_inicial DECIMAL(10,2),
    valor_alvo DECIMAL(10,2),
    valor_atual DECIMAL(10,2),
    unidade_medida VARCHAR(50),
    
    -- Período
    data_inicio DATE NOT NULL,
    data_fim DATE,
    data_conclusao DATE,
    
    -- Progresso
    progresso_percentual DECIMAL(5,2) DEFAULT 0,
    progresso_diario_necessario DECIMAL(10,2),
    progresso_diario_realizado DECIMAL(10,2),
    dias_consecutivos INTEGER DEFAULT 0,
    
    -- Dificuldade e importância
    dificuldade_estimada VARCHAR(20) CHECK (dificuldade_estimada IN ('muito_facil', 'facil', 'moderada', 'dificil', 'muito_dificil')),
    importancia_usuario INTEGER CHECK (importancia_usuario BETWEEN 1 AND 5),
    
    -- Status
    status VARCHAR(30) DEFAULT 'ativa' CHECK (status IN ('ativa', 'em_andamento', 'concluida', 'cancelada', 'suspensa', 'expirada')),
    motivo_cancelamento TEXT,
    
    -- Motivação
    motivacao_usuario TEXT,
    recompensa_planejada TEXT,
    
    -- Suporte
    recursos_apoio TEXT[],
    pessoa_apoio VARCHAR(150),
    
    -- Acompanhamento
    checkins_semanais INTEGER DEFAULT 0,
    data_ultimo_checkin DATE,
    feedback_progresso TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de check-ins diários
CREATE TABLE checkins_diarios (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    
    -- Data
    data_checkin DATE NOT NULL,
    hora_checkin TIME,
    
    -- Humor e bem-estar
    humor VARCHAR(30) CHECK (humor IN ('muito_feliz', 'feliz', 'neutro', 'triste', 'muito_triste', 'ansioso', 'estressado', 'cansado')),
    energia_nivel INTEGER CHECK (energia_nivel BETWEEN 1 AND 10),
    estresse_nivel INTEGER CHECK (estresse_nivel BETWEEN 1 AND 10),
    qualidade_sono_noite_anterior INTEGER CHECK (qualidade_sono_noite_anterior BETWEEN 1 AND 10),
    
    -- Sintomas
    sintomas_presentes TEXT[],
    intensidade_sintomas VARCHAR(20),
    
    -- Atividades
    exercicio_realizado BOOLEAN DEFAULT FALSE,
    tipo_exercicio VARCHAR(100),
    duracao_exercicio_minutos INTEGER,
    intensidade_exercicio VARCHAR(20),
    
    -- Alimentação
    alimentacao_saudavel INTEGER CHECK (alimentacao_saudavel BETWEEN 1 AND 5),
    refeicoes_hoje INTEGER,
    agua_consumida_ml INTEGER,
    
    -- Medicamentos
    medicamentos_tomados BOOLEAN DEFAULT FALSE,
    medicamentos_omitidos TEXT[],
    
    -- Desafios
    desafios_dia TEXT,
    conquistas_dia TEXT,
    
    -- Observações
    observacoes TEXT,
    foto_dia_url TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(usuario_id, data_checkin)
);

-- Tabela de rede de apoio
CREATE TABLE rede_apoio (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    
    -- Contato
    nome_contato VARCHAR(150) NOT NULL,
    tipo_relacionamento VARCHAR(50) CHECK (tipo_relacionamento IN ('familia', 'amigo', 'profissional_saude', 'cuidador', 'outro')),
    parentesco VARCHAR(50),
    
    -- Contato
    telefone_principal VARCHAR(20),
    telefone_secundario VARCHAR(20),
    email VARCHAR(255),
    whatsapp VARCHAR(20),
    
    -- Endereço
    endereco_completo TEXT,
    cidade VARCHAR(100),
    estado VARCHAR(2),
    
    -- Papel na saúde
    papel_saude VARCHAR(100), -- "acompanhante_consultas", "emergencia", "suporte_emocional", "administracao_medicamentos"
    nivel_acesso VARCHAR(30) CHECK (nivel_acesso IN ('completo', 'parcial', 'limitado', 'somente_emergencia')),
    recebe_alertas BOOLEAN DEFAULT FALSE,
    tipos_alertas_receber TEXT[],
    
    -- Disponibilidade
    disponibilidade_dias_semana VARCHAR(50)[],
    disponibilidade_horarios TEXT,
    preferencia_contato VARCHAR(50),
    
    -- Status
    ativo BOOLEAN DEFAULT TRUE,
    data_ultimo_contato DATE,
    
    -- Informações adicionais
    observacoes TEXT,
    foto_contato_url TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de dispositivos conectados
CREATE TABLE dispositivos_conectados (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    
    -- Identificação
    nome_dispositivo VARCHAR(150) NOT NULL,
    tipo_dispositivo VARCHAR(50) NOT NULL CHECK (tipo_dispositivo IN ('monitor_pressao', 'glicosimetro', 'balanca_inteligente', 'smartwatch', 'oximetro', 'outro')),
    marca VARCHAR(100),
    modelo VARCHAR(100),
    numero_serie VARCHAR(100),
    
    -- Conexão
    protocolo_conexao VARCHAR(50) CHECK (protocolo_conexao IN ('bluetooth', 'wifi', 'usb', 'nfc', 'manual')),
    endereco_mac VARCHAR(20),
    identificador_bluetooth VARCHAR(100),
    
    -- Configuração
    configuracao_dispositivo JSONB,
    frequencia_sincronizacao_minutos INTEGER,
    intervalo_medicao_padrao_minutos INTEGER,
    
    -- Status
    ativo BOOLEAN DEFAULT TRUE,
    conectado BOOLEAN DEFAULT FALSE,
    data_ultima_conexao TIMESTAMP,
    data_ultima_sincronizacao TIMESTAMP,
    
    -- Dados
    dados_ultima_medicao JSONB,
    total_medicoes_sincronizadas INTEGER DEFAULT 0,
    
    -- Problemas
    problemas_detectados TEXT[],
    data_ultimo_problema DATE,
    
    -- Manutenção
    data_aquisicao DATE,
    garantia_ate DATE,
    proxima_calibracao DATE,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de relatórios e análises
CREATE TABLE relatorios_analises (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    
    -- Identificação
    tipo_relatorio VARCHAR(50) NOT NULL CHECK (tipo_relatorio IN ('diario', 'semanal', 'mensal', 'trimestral', 'anual', 'personalizado', 'consulta', 'emergencia')),
    nome_relatorio VARCHAR(200) NOT NULL,
    periodo_inicio DATE NOT NULL,
    periodo_fim DATE NOT NULL,
    
    -- Conteúdo
    dados_analisados JSONB,
    metricas_calculadas JSONB,
    tendencias_identificadas JSONB,
    anomalias_detectadas JSONB,
    
    -- Visualização
    graficos_gerados TEXT[], -- URLs ou identificadores
    visualizacoes_preferidas JSONB,
    
    -- Recomendações
    insights_gerados TEXT[],
    recomendacoes_relatorio TEXT[],
    acoes_sugeridas TEXT[],
    
    -- Status
    status_geracao VARCHAR(30) DEFAULT 'processando' CHECK (status_geracao IN ('processando', 'concluido', 'erro', 'cancelado')),
    data_geracao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    duracao_geracao_segundos INTEGER,
    
    -- Compartilhamento
    compartilhado_com TEXT[], -- IDs de usuários ou emails
    data_compartilhamento TIMESTAMP,
    nivel_acesso_compartilhado VARCHAR(30),
    
    -- Arquivos
    arquivo_pdf_url TEXT,
    arquivo_excel_url TEXT,
    arquivo_imagem_url TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de auditoria e logs
CREATE TABLE logs_auditoria (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- Contexto
    usuario_id UUID REFERENCES usuarios(id) ON DELETE SET NULL,
    tipo_evento VARCHAR(50) NOT NULL,
    modulo_sistema VARCHAR(100) NOT NULL,
    
    -- Detalhes
    acao_realizada VARCHAR(200) NOT NULL,
    dados_anteriores JSONB,
    dados_novos JSONB,
    diferencas JSONB,
    
    -- Origem
    ip_origem INET,
    user_agent TEXT,
    dispositivo_origem VARCHAR(100),
    localizacao_geografica VARCHAR(100),
    
    -- Resultado
    sucesso BOOLEAN DEFAULT TRUE,
    codigo_resposta INTEGER,
    mensagem_erro TEXT,
    tempo_execucao_ms INTEGER,
    
    -- Severidade
    nivel_severidade VARCHAR(20) CHECK (nivel_severidade IN ('debug', 'info', 'warning', 'error', 'critical')),
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de integrações externas
CREATE TABLE integracoes_externas (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE CASCADE,
    
    -- Identificação
    nome_integracao VARCHAR(100) NOT NULL,
    tipo_integracao VARCHAR(50) CHECK (tipo_integracao IN ('saude', 'fitness', 'laboratorio', 'clinica', 'farmacia', 'emergencia', 'outro')),
    provedor VARCHAR(150),
    
    -- Autenticação
    token_acesso TEXT,
    token_atualizacao TEXT,
    data_expiracao_token TIMESTAMP,
    escopos_autorizados TEXT[],
    
    -- Configuração
    configuracao JSONB,
    sincronizacao_automatica BOOLEAN DEFAULT FALSE,
    intervalo_sincronizacao_minutos INTEGER,
    
    -- Status
    ativa BOOLEAN DEFAULT TRUE,
    data_ultima_sincronizacao TIMESTAMP,
    status_ultima_sincronizacao VARCHAR(30),
    erro_ultima_sincronizacao TEXT,
    
    -- Dados
    dados_sincronizados JSONB,
    total_registros_sincronizados INTEGER DEFAULT 0,
    
    -- Permissões
    permissoes_concedidas TEXT[],
    dados_compartilhados TEXT[],
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- =============================================
-- ÍNDICES PARA PERFORMANCE
-- =============================================

-- Índices para usuários
CREATE INDEX idx_usuarios_email ON usuarios(email);
CREATE INDEX idx_usuarios_cpf ON usuarios(cpf);
CREATE INDEX idx_usuarios_tipo_conta ON usuarios(tipo_conta);
CREATE INDEX idx_usuarios_ultima_atividade ON usuarios(data_ultima_atividade DESC);

-- Índices para medições
CREATE INDEX idx_medicoes_usuario_data ON medicoes_saude(usuario_id, data_hora_medicao DESC);
CREATE INDEX idx_medicoes_tipo_data ON medicoes_saude(tipo_medicao, data_hora_medicao DESC);
CREATE INDEX idx_medicoes_classificacao ON medicoes_saude(classificacao_pressao);
CREATE INDEX idx_medicoes_localizacao ON medicoes_saude USING GIST (point(longitude, latitude));

-- Índices para alertas
CREATE INDEX idx_alertas_usuario_status ON alertas_notificacoes(usuario_id, status);
CREATE INDEX idx_alertas_nivel_data ON alertas_notificacoes(nivel, data_hora_criacao DESC);
CREATE INDEX idx_alertas_nao_visualizados ON alertas_notificacoes(usuario_id) WHERE status IN ('ativo', 'pendente');

-- Índices para medicamentos
CREATE INDEX idx_medicamentos_usuario_ativo ON medicamentos(usuario_id, ativo);
CREATE INDEX idx_medicamentos_proxima_administracao ON medicamentos(proxima_administracao) WHERE ativo = TRUE AND em_uso = TRUE;

-- Índices para consultas
CREATE INDEX idx_consultas_usuario_data ON consultas_medicas(usuario_id, data_hora_consulta DESC);
CREATE INDEX idx_consultas_status_data ON consultas_medicas(status, data_hora_consulta);

-- Índices para previsões
CREATE INDEX idx_previsoes_usuario_tipo ON previsoes_analises(usuario_id, tipo_analise);
CREATE INDEX idx_previsoes_classificacao_data ON previsoes_analises(classificacao_risco, data_hora_analise DESC);

-- Índices para recomendações
CREATE INDEX idx_recomendacoes_usuario_status ON recomendacoes_personalizadas(usuario_id, status);
CREATE INDEX idx_recomendacoes_prioridade_data ON recomendacoes_personalizadas(prioridade, data_criacao DESC);

-- Índices para metas
CREATE INDEX idx_metas_usuario_status ON metas_saude(usuario_id, status);
CREATE INDEX idx_metas_progresso ON metas_saude(progresso_percentual) WHERE status = 'ativa';

-- Índices para check-ins
CREATE INDEX idx_checkins_usuario_data ON checkins_diarios(usuario_id, data_checkin DESC);

-- Índices para logs
CREATE INDEX idx_logs_usuario_data ON logs_auditoria(usuario_id, created_at DESC);
CREATE INDEX idx_logs_tipo_severidade ON logs_auditoria(tipo_evento, nivel_severidade, created_at DESC);

-- =============================================
-- FUNÇÕES E PROCEDIMENTOS
-- =============================================

-- Função para calcular IMC
CREATE OR REPLACE FUNCTION calcular_imc(peso_kg DECIMAL, altura_cm DECIMAL)
RETURNS DECIMAL AS $$
BEGIN
    IF peso_kg IS NULL OR altura_cm IS NULL OR altura_cm = 0 THEN
        RETURN NULL;
    END IF;
    RETURN ROUND(peso_kg / ((altura_cm / 100) * (altura_cm / 100)), 2);
END;
$$ LANGUAGE plpgsql;

-- Função para classificar pressão arterial
CREATE OR REPLACE FUNCTION classificar_pressao_arterial(sistolica INTEGER, diastolica INTEGER)
RETURNS VARCHAR(50) AS $$
BEGIN
    IF sistolica IS NULL OR diastolica IS NULL THEN
        RETURN 'indeterminado';
    ELSIF sistolica < 90 OR diastolica < 60 THEN
        RETURN 'hipotensao';
    ELSIF sistolica < 120 AND diastolica < 80 THEN
        RETURN 'normal';
    ELSIF (sistolica BETWEEN 120 AND 129) AND diastolica < 80 THEN
        RETURN 'elevada';
    ELSIF (sistolica BETWEEN 130 AND 139) OR (diastolica BETWEEN 80 AND 89) THEN
        RETURN 'hipertensao_estagio_1';
    ELSIF (sistolica BETWEEN 140 AND 179) OR (diastolica BETWEEN 90 AND 119) THEN
        RETURN 'hipertensao_estagio_2';
    ELSIF sistolica >= 180 OR diastolica >= 120 THEN
        RETURN 'crise_hipertensiva';
    ELSE
        RETURN 'indeterminado';
    END IF;
END;
$$ LANGUAGE plpgsql;

-- Função para calcular risco cardiovascular (simplificada)
CREATE OR REPLACE FUNCTION calcular_risco_cardiovascular(
    idade INTEGER,
    sistolica_media INTEGER,
    colesterol_total INTEGER,
    hdl INTEGER,
    fumante BOOLEAN,
    diabetico BOOLEAN
)
RETURNS DECIMAL AS $$
DECLARE
    pontuacao DECIMAL := 0;
BEGIN
    -- Base idade
    IF idade < 40 THEN pontuacao := pontuacao + 5;
    ELSIF idade < 50 THEN pontuacao := pontuacao + 10;
    ELSIF idade < 60 THEN pontuacao := pontuacao + 15;
    ELSIF idade < 70 THEN pontuacao := pontuacao + 20;
    ELSE pontuacao := pontuacao + 25;
    END IF;
    
    -- Pressão arterial
    IF sistolica_media < 120 THEN pontuacao := pontuacao + 0;
    ELSIF sistolica_media < 130 THEN pontuacao := pontuacao + 5;
    ELSIF sistolica_media < 140 THEN pontuacao := pontuacao + 10;
    ELSIF sistolica_media < 160 THEN pontuacao := pontuacao + 15;
    ELSE pontuacao := pontuacao + 20;
    END IF;
    
    -- Colesterol
    IF colesterol_total < 200 THEN pontuacao := pontuacao + 0;
    ELSIF colesterol_total < 240 THEN pontuacao := pontuacao + 5;
    ELSIF colesterol_total < 280 THEN pontuacao := pontuacao + 10;
    ELSE pontuacao := pontuacao + 15;
    END IF;
    
    -- HDL
    IF hdl >= 60 THEN pontuacao := pontuacao - 5;
    ELSIF hdl >= 40 THEN pontuacao := pontuacao + 0;
    ELSE pontuacao := pontuacao + 5;
    END IF;
    
    -- Fatores de risco
    IF fumante THEN pontuacao := pontuacao + 10; END IF;
    IF diabetico THEN pontuacao := pontuacao + 15; END IF;
    
    -- Converter para probabilidade (simplificado)
    RETURN ROUND(1 / (1 + EXP(-pontuacao * 0.1)), 4);
END;
$$ LANGUAGE plpgsql;

-- Trigger para atualizar IMC automaticamente
CREATE OR REPLACE FUNCTION atualizar_imc_trigger()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.peso_kg IS NOT NULL AND NEW.altura_cm IS NOT NULL THEN
        NEW.imc := calcular_imc(NEW.peso_kg, NEW.altura_cm);
    END IF;
    
    IF NEW.pressao_sistolica IS NOT NULL AND NEW.pressao_diastolica IS NOT NULL THEN
        NEW.classificacao_pressao := classificar_pressao_arterial(NEW.pressao_sistolica, NEW.pressao_diastolica);
        NEW.pressao_media := ROUND((2 * NEW.pressao_diastolica + NEW.pressao_sistolica) / 3);
        NEW.pressao_pulso := NEW.pressao_sistolica - NEW.pressao_diastolica;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trig_atualizar_campos_medicao
BEFORE INSERT OR UPDATE ON medicoes_saude
FOR EACH ROW EXECUTE FUNCTION atualizar_imc_trigger();

-- Trigger para atualizar timestamp de atualização
CREATE OR REPLACE FUNCTION atualizar_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Aplicar trigger a todas as tabelas que têm updated_at
DO $$ 
DECLARE 
    tabela RECORD;
BEGIN
    FOR tabela IN 
        SELECT tablename 
        FROM pg_tables 
        WHERE schemaname = 'public' 
        AND tablename NOT LIKE 'pg_%'
    LOOP
        IF EXISTS (
            SELECT 1 
            FROM information_schema.columns 
            WHERE table_name = tabela.tablename 
            AND column_name = 'updated_at'
        ) THEN
            EXECUTE format('
                CREATE TRIGGER trig_atualizar_%s
                BEFORE UPDATE ON %I
                FOR EACH ROW EXECUTE FUNCTION atualizar_timestamp()',
                tabela.tablename, tabela.tablename);
        END IF;
    END LOOP;
END $$;

-- =============================================
-- VIEWS PARA ANÁLISE
-- =============================================

-- View para dashboard do usuário
CREATE VIEW view_dashboard_usuario AS
SELECT 
    u.id as usuario_id,
    u.nome_apresentacao,
    u.foto_perfil_url,
    
    -- Últimas medições
    (SELECT ms.pressao_sistolica 
     FROM medicoes_saude ms 
     WHERE ms.usuario_id = u.id 
     AND ms.tipo_medicao = 'pressao_arterial'
     ORDER BY ms.data_hora_medicao DESC 
     LIMIT 1) as ultima_pressao_sistolica,
    
    (SELECT ms.pressao_diastolica 
     FROM medicoes_saude ms 
     WHERE ms.usuario_id = u.id 
     AND ms.tipo_medicao = 'pressao_arterial'
     ORDER BY ms.data_hora_medicao DESC 
     LIMIT 1) as ultima_pressao_diastolica,
    
    -- Estatísticas recentes
    (SELECT COUNT(*) 
     FROM medicoes_saude ms 
     WHERE ms.usuario_id = u.id 
     AND ms.data_hora_medicao >= CURRENT_DATE - INTERVAL '7 days') as medicoes_7_dias,
    
    -- Alertas pendentes
    (SELECT COUNT(*) 
     FROM alertas_notificacoes an 
     WHERE an.usuario_id = u.id 
     AND an.status IN ('ativo', 'pendente')) as alertas_pendentes,
    
    -- Próximas consultas
    (SELECT COUNT(*) 
     FROM consultas_medicas cm 
     WHERE cm.usuario_id = u.id 
     AND cm.status IN ('agendada', 'confirmada')
     AND cm.data_hora_consulta >= CURRENT_TIMESTAMP) as consultas_agendadas,
    
    -- Metas em andamento
    (SELECT COUNT(*) 
     FROM metas_saude ms 
     WHERE ms.usuario_id = u.id 
     AND ms.status = 'ativa') as metas_ativas,
    
    -- Progresso geral
    (SELECT AVG(ms.progresso_percentual) 
     FROM metas_saude ms 
     WHERE ms.usuario_id = u.id 
     AND ms.status = 'ativa') as progresso_medio_metas
    
FROM usuarios u
WHERE u.ativo = TRUE;

-- View para análise de tendências
CREATE VIEW view_tendencias_saude AS
SELECT 
    usuario_id,
    DATE(data_hora_medicao) as data_medicao,
    tipo_medicao,
    
    -- Estatísticas diárias
    AVG(pressao_sistolica) as media_sistolica_diaria,
    AVG(pressao_diastolica) as media_diastolica_diaria,
    AVG(frequencia_cardiaca_bpm) as media_fc_diaria,
    AVG(glicemia_jejum_mg_dl) as media_glicemia_diaria,
    
    -- Tendência (comparação com dia anterior)
    LAG(AVG(pressao_sistolica), 1) OVER (
        PARTITION BY usuario_id, tipo_medicao 
        ORDER BY DATE(data_hora_medicao)
    ) as sistolica_dia_anterior,
    
    -- Classificação do dia
    CASE 
        WHEN AVG(pressao_sistolica) < 120 AND AVG(pressao_diastolica) < 80 THEN 'otimo'
        WHEN AVG(pressao_sistolica) < 130 AND AVG(pressao_diastolica) < 85 THEN 'bom'
        WHEN AVG(pressao_sistolica) < 140 AND AVG(pressao_diastolica) < 90 THEN 'atenção'
        ELSE 'preocupante'
    END as classificacao_dia
    
FROM medicoes_saude
WHERE data_hora_medicao >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY usuario_id, DATE(data_hora_medicao), tipo_medicao;

-- =============================================
-- POPULAÇÃO INICIAL (CONFIGURAÇÕES)
-- =============================================

INSERT INTO configuracoes_sistema (chave, valor, tipo, descricao, categoria, editavel) VALUES
-- Configurações de Saúde
('limite_pressao_sistolica_alerta', '140', 'inteiro', 'Limite superior para alerta de pressão sistólica', 'saude', true),
('limite_pressao_diastolica_alerta', '90', 'inteiro', 'Limite superior para alerta de pressão diastólica', 'saude', true),
('limite_glicemia_jejum_alerta', '126', 'inteiro', 'Limite superior para alerta de glicemia em jejum (mg/dL)', 'saude', true),
('limite_frequencia_cardiaca_alerta', '100', 'inteiro', 'Limite superior para alerta de frequência cardíaca', 'saude', true),
('intervalo_medicao_padrao_minutos', '60', 'inteiro', 'Intervalo padrão entre medições automáticas', 'sistema', true),

-- Configurações de Notificação
('notificacoes_alertas_urgentes', 'true', 'booleano', 'Enviar notificações para alertas urgentes', 'notificacao', true),
('notificacoes_lembretes_medicacao', 'true', 'booleano', 'Enviar lembretes de medicação', 'notificacao', true),
('notificacoes_resumos_diarios', 'false', 'booleano', 'Enviar resumo diário de saúde', 'notificacao', true),
('notificacoes_desempenho_semanal', 'true', 'booleano', 'Enviar relatório de desempenho semanal', 'notificacao', true),

-- Configurações de Privacidade
('compartilhar_dados_familiares', 'false', 'booleano', 'Compartilhar dados com familiares autorizados', 'privacidade', true),
('compartilhar_dados_profissionais', 'true', 'booleano', 'Compartilhar dados com profissionais de saúde', 'privacidade', true),
('armazenamento_dados_local', 'true', 'booleano', 'Armazenar dados localmente no dispositivo', 'privacidade', true),
('retencao_dados_meses', '24', 'inteiro', 'Período de retenção de dados em meses', 'privacidade', false),

-- Configurações de IA
('modelo_risco_cardiovascular', 'xgboost_v2.1', 'texto', 'Modelo de IA para risco cardiovascular', 'ia', false),
('acuracia_minima_modelos', '0.90', 'decimal', 'Acurácia mínima para modelos em produção', 'ia', false),
('intervalo_retreinamento_modelos_dias', '90', 'inteiro', 'Intervalo para retreinamento dos modelos (dias)', 'ia', false),
('limiar_alerta_risco_alto', '0.70', 'decimal', 'Limiar para alerta de risco alto', 'ia', true);

-- =============================================
-- PERMISSÕES E ROLES
-- =============================================

-- Criar roles específicas
DO $$ 
BEGIN
    -- Role para administradores do sistema
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'cardiosafe_admin') THEN
        CREATE ROLE cardiosafe_admin;
    END IF;
    
    -- Role para profissionais de saúde
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'cardiosafe_profissional') THEN
        CREATE ROLE cardiosafe_profissional;
    END IF;
    
    -- Role para usuários comuns
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'cardiosafe_usuario') THEN
        CREATE ROLE cardiosafe_usuario;
    END IF;
    
    -- Role para familiares/cuidadores
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'cardiosafe_familiar') THEN
        CREATE ROLE cardiosafe_familiar;
    END IF;
    
    -- Role apenas para leitura (relatórios, analytics)
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'cardiosafe_leitura') THEN
        CREATE ROLE cardiosafe_leitura;
    END IF;
END $$;

-- Conceder permissões básicas
GRANT CONNECT ON DATABASE cardiosafe TO cardiosafe_admin, cardiosafe_profissional, cardiosafe_usuario, cardiosafe_familiar, cardiosafe_leitura;

-- Configurar permissões detalhadas (exemplo simplificado)
-- Nota: Em produção, configurar permissões granulares por tabela/coluna

-- =============================================
-- BACKUP AUTOMÁTICO (CONFIGURAÇÃO INICIAL)
-- =============================================

-- Criar função para backup lógico de dados sensíveis
CREATE OR REPLACE FUNCTION backup_dados_sensiveis()
RETURNS VOID AS $$
BEGIN
    -- Em produção, implementar lógica de backup
    -- Pode ser integrado com pg_dump, AWS S3, etc.
    RAISE NOTICE 'Backup de dados sensíveis executado em %', CURRENT_TIMESTAMP;
END;
$$ LANGUAGE plpgsql;

-- =============================================
-- MIGRAÇÕES AUTOMÁTICAS (EXEMPLO)
-- =============================================

-- Tabela para controle de migrações
CREATE TABLE IF NOT EXISTS migracoes_banco_dados (
    id SERIAL PRIMARY KEY,
    nome_migracao VARCHAR(200) UNIQUE NOT NULL,
    data_aplicacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    sucesso BOOLEAN DEFAULT TRUE,
    tempo_execucao_ms INTEGER,
    erro TEXT
);

-- Inserir migração atual
INSERT INTO migracoes_banco_dados (nome_migracao, data_aplicacao, sucesso) 
VALUES ('schema_inicial_v1.0.0', CURRENT_TIMESTAMP, true);

COMMIT;

-- =============================================
-- COMENTÁRIOS DAS TABELAS (DOCUMENTAÇÃO)
-- =============================================

COMMENT ON TABLE usuarios IS 'Tabela principal de usuários do sistema CardioSafe';
COMMENT ON TABLE perfis_saude IS 'Perfil completo de saúde dos usuários, incluindo histórico e hábitos';
COMMENT ON TABLE medicoes_saude IS 'Registro de todas as medições de saúde realizadas pelos usuários';
COMMENT ON TABLE medicamentos IS 'Controle completo de medicamentos dos usuários';
COMMENT ON TABLE previsoes_analises IS 'Resultados de análises preditivas e modelos de IA';
COMMENT ON TABLE alertas_notificacoes IS 'Sistema de alertas e notificações do sistema';

COMMENT ON COLUMN usuarios.email IS 'Email único para login e comunicação';
COMMENT ON COLUMN usuarios.senha_hash IS 'Hash da senha (bcrypt/scrypt)';
COMMENT ON COLUMN usuarios.tipo_conta IS 'Tipo de conta: paciente, familiar, profissional, administrador';

COMMENT ON COLUMN medicoes_saude.classificacao_pressao IS 'Classificação automática baseada em diretrizes médicas';
COMMENT ON COLUMN medicoes_saude.confianca_medicao IS 'Nível de confiança da medição (baseado em dispositivo, condições, etc.)';

-- =============================================
-- FIM DO SCHEMA PRINCIPAL
-- =============================================
