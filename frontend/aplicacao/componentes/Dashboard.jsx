import React, { useState, useEffect } from 'react';
import {
  Container,
  Grid,
  Paper,
  Typography,
  Box,
  Card,
  CardContent,
  Button,
  IconButton,
  LinearProgress,
  Chip,
  Alert,
  useTheme
} from '@mui/material';
import {
  Favorite,
  FavoriteBorder,
  TrendingUp,
  TrendingDown,
  AccessTime,
  Warning,
  CheckCircle,
  Add,
  Refresh,
  ShowChart
} from '@mui/icons-material';
import { LineChart, Line, BarChart, Bar, PieChart, Pie, Cell } from 'recharts';
import api from '../services/api';

const Dashboard = () => {
  const theme = useTheme();
  const [loading, setLoading] = useState(true);
  const [dashboardData, setDashboardData] = useState(null);
  const [alertas, setAlertas] = useState([]);
  const [medicoesRecentes, setMedicoesRecentes] = useState([]);

  useEffect(() => {
    carregarDashboard();
    carregarAlertas();
    carregarMedicoesRecentes();
  }, []);

  const carregarDashboard = async () => {
    try {
      setLoading(true);
      const response = await api.get('/usuarios/dashboard');
      setDashboardData(response.data);
    } catch (error) {
      console.error('Erro ao carregar dashboard:', error);
    } finally {
      setLoading(false);
    }
  };

  const carregarAlertas = async () => {
    try {
      const response = await api.get('/alertas?status=ativo&limite=5');
      setAlertas(response.data.alertas);
    } catch (error) {
      console.error('Erro ao carregar alertas:', error);
    }
  };

  const carregarMedicoesRecentes = async () => {
    try {
      const response = await api.get('/medicoes?limite=10');
      setMedicoesRecentes(response.data.medicoes);
    } catch (error) {
      console.error('Erro ao carregar medições:', error);
    }
  };

  const renderStatusPressao = (sistolica, diastolica) => {
    if (!sistolica || !diastolica) return null;
    
    let status = 'normal';
    let cor = theme.palette.success.main;
    let icone = <CheckCircle />;
    
    if (sistolica >= 140 || diastolica >= 90) {
      status = 'elevada';
      cor = theme.palette.error.main;
      icone = <Warning />;
    } else if (sistolica >= 130 || diastolica >= 85) {
      status = 'atencao';
      cor = theme.palette.warning.main;
      icone = <Warning />;
    }
    
    return (
      <Box display="flex" alignItems="center" gap={1}>
        {icone}
        <Typography variant="body2" color={cor}>
          {status.toUpperCase()}
        </Typography>
      </Box>
    );
  };

  const dadosGraficoPressao = [
    { name: 'Seg', sistolica: 125, diastolica: 80 },
    { name: 'Ter', sistolica: 128, diastolica: 82 },
    { name: 'Qua', sistolica: 122, diastolica: 78 },
    { name: 'Qui', sistolica: 135, diastolica: 85 },
    { name: 'Sex', sistolica: 130, diastolica: 83 },
    { name: 'Sáb', sistolica: 127, diastolica: 81 },
    { name: 'Dom', sistolica: 125, diastolica: 80 },
  ];

  const dadosGraficoMetas = [
    { name: 'Pressão', value: 75, cor: theme.palette.primary.main },
    { name: 'Exercício', value: 60, cor: theme.palette.secondary.main },
    { name: 'Peso', value: 40, cor: theme.palette.success.main },
    { name: 'Medicação', value: 90, cor: theme.palette.warning.main },
  ];

  if (loading) {
    return (
      <Container>
        <LinearProgress />
      </Container>
    );
  }

  return (
    <Container maxWidth="xl" sx={{ mt: 4, mb: 4 }}>
      <Grid container spacing={3}>
        {/* Cabeçalho */}
        <Grid item xs={12}>
          <Paper sx={{ p: 3 }}>
            <Box display="flex" justifyContent="space-between" alignItems="center">
              <Box>
                <Typography variant="h4" gutterBottom>
                  Bem-vindo, {dashboardData?.usuario?.nome || 'Usuário'}!
                </Typography>
                <Typography variant="body1" color="textSecondary">
                  Seu acompanhamento cardiovascular em {new Date().toLocaleDateString('pt-BR')}
                </Typography>
              </Box>
              <Button
                variant="contained"
                startIcon={<Add />}
                onClick={() => window.location.href = '/medicoes/nova'}
              >
                Nova Medição
              </Button>
            </Box>
          </Paper>
        </Grid>

        {/* Cards de Resumo */}
        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" justifyContent="space-between" alignItems="center">
                <Typography color="textSecondary" gutterBottom>
                  Pressão Arterial
                </Typography>
                <IconButton size="small">
                  <Favorite style={{ color: theme.palette.error.main }} />
                </IconButton>
              </Box>
              {dashboardData?.ultima_pressao ? (
                <>
                  <Typography variant="h3" component="div">
                    {dashboardData.ultima_pressao.sistolica}/{dashboardData.ultima_pressao.diastolica}
                  </Typography>
                  <Typography variant="body2" color="textSecondary">
                    mmHg
                  </Typography>
                  {renderStatusPressao(
                    dashboardData.ultima_pressao.sistolica,
                    dashboardData.ultima_pressao.diastolica
                  )}
                </>
              ) : (
                <Typography variant="body1">Nenhuma medição recente</Typography>
              )}
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" justifyContent="space-between" alignItems="center">
                <Typography color="textSecondary" gutterBottom>
                  Frequência Cardíaca
                </Typography>
                <IconButton size="small">
                  <AccessTime />
                </IconButton>
              </Box>
              {dashboardData?.ultima_fc ? (
                <>
                  <Typography variant="h3" component="div">
                    {dashboardData.ultima_fc}
                  </Typography>
                  <Typography variant="body2" color="textSecondary">
                    bpm
                  </Typography>
                  <Box display="flex" alignItems="center" gap={1}>
                    {dashboardData.ultima_fc > 100 ? (
                      <TrendingUp color="warning" />
                    ) : dashboardData.ultima_fc < 60 ? (
                      <TrendingDown color="info" />
                    ) : (
                      <CheckCircle color="success" />
                    )}
                    <Typography variant="body2">
                      {dashboardData.ultima_fc > 100 ? 'Elevada' : 
                       dashboardData.ultima_fc < 60 ? 'Baixa' : 'Normal'}
                    </Typography>
                  </Box>
                </>
              ) : (
                <Typography variant="body1">Nenhuma medição recente</Typography>
              )}
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" justifyContent="space-between" alignItems="center">
                <Typography color="textSecondary" gutterBottom>
                  Metas em Andamento
                </Typography>
                <IconButton size="small">
                  <ShowChart />
                </IconButton>
              </Box>
              <Typography variant="h3" component="div">
                {dashboardData?.metas_ativas || 0}
              </Typography>
              <Typography variant="body2" color="textSecondary">
                metas ativas
              </Typography>
              <LinearProgress 
                variant="determinate" 
                value={dashboardData?.progresso_medio_metas || 0}
                sx={{ mt: 2 }}
              />
              <Typography variant="body2" sx={{ mt: 1 }}>
                {dashboardData?.progresso_medio_metas?.toFixed(1) || 0}% de progresso médio
              </Typography>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={3}>
          <Card>
            <CardContent>
              <Box display="flex" justifyContent="space-between" alignItems="center">
                <Typography color="textSecondary" gutterBottom>
                  Alertas Ativos
                </Typography>
                <IconButton size="small">
                  <Warning />
                </IconButton>
              </Box>
              <Typography variant="h3" component="div">
                {dashboardData?.alertas_pendentes || 0}
              </Typography>
              <Typography variant="body2" color="textSecondary">
                atenção necessária
              </Typography>
              <Button
                variant="outlined"
                size="small"
                sx={{ mt: 2 }}
                onClick={() => window.location.href = '/alertas'}
              >
                Ver Alertas
              </Button>
            </CardContent>
          </Card>
        </Grid>

        {/* Gráfico de Pressão Arterial */}
        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Tendência da Pressão Arterial (Últimos 7 dias)
            </Typography>
            <Box height={300}>
              <LineChart width={800} height={300} data={dadosGraficoPressao}>
                <Line 
                  type="monotone" 
                  dataKey="sistolica" 
                  stroke={theme.palette.error.main}
                  name="Sistólica"
                  strokeWidth={2}
                />
                <Line 
                  type="monotone" 
                  dataKey="diastolica" 
                  stroke={theme.palette.info.main}
                  name="Diastólica"
                  strokeWidth={2}
                />
              </LineChart>
            </Box>
          </Paper>
        </Grid>

        {/* Progresso das Metas */}
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Progresso das Metas
            </Typography>
            <Box height={300} display="flex" alignItems="center" justifyContent="center">
              <PieChart width={300} height={300}>
                <Pie
                  data={dadosGraficoMetas}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={(entry) => `${entry.name}: ${entry.value}%`}
                  outerRadius={100}
                  fill="#8884d8"
                  dataKey="value"
                >
                  {dadosGraficoMetas.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.cor} />
                  ))}
                </Pie>
              </PieChart>
            </Box>
          </Paper>
        </Grid>

        {/* Alertas Recentes */}
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 3 }}>
            <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
              <Typography variant="h6">
                Alertas Recentes
              </Typography>
              <Button
                size="small"
                startIcon={<Refresh />}
                onClick={carregarAlertas}
              >
                Atualizar
              </Button>
            </Box>
            
            {alertas.length > 0 ? (
              alertas.map((alerta, index) => (
                <Alert
                  key={index}
                  severity={
                    alerta.nivel === 'critico' ? 'error' :
                    alerta.nivel === 'alto' ? 'warning' :
                    alerta.nivel === 'moderado' ? 'info' : 'success'
                  }
                  sx={{ mb: 2 }}
                  action={
                    <Button color="inherit" size="small">
                      VER
                    </Button>
                  }
                >
                  <Typography variant="body2" fontWeight="bold">
                    {alerta.titulo}
                  </Typography>
                  <Typography variant="body2">
                    {alerta.mensagem}
                  </Typography>
                </Alert>
              ))
            ) : (
              <Alert severity="success">
                Nenhum alerta ativo no momento.
              </Alert>
            )}
          </Paper>
        </Grid>

        {/* Recomendações */}
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Recomendações do Dia
            </Typography>
            
            {dashboardData?.recomendacoes?.map((recomendacao, index) => (
              <Card key={index} sx={{ mb: 2 }}>
                <CardContent>
                  <Box display="flex" justifyContent="space-between" alignItems="start">
                    <Box>
                      <Typography variant="subtitle1" gutterBottom>
                        {recomendacao.titulo}
                      </Typography>
                      <Typography variant="body2" color="textSecondary" paragraph>
                        {recomendacao.descricao}
                      </Typography>
                      <Chip 
                        label={recomendacao.prioridade}
                        size="small"
                        color={
                          recomendacao.prioridade === 'urgente' ? 'error' :
                          recomendacao.prioridade === 'alta' ? 'warning' :
                          'primary'
                        }
                      />
                    </Box>
                    <Button variant="outlined" size="small">
                      Concluir
                    </Button>
                  </Box>
                </CardContent>
              </Card>
            )) || (
              <Alert severity="info">
                Nenhuma recomendação disponível no momento.
              </Alert>
            )}
          </Paper>
        </Grid>

        {/* Ações Rápidas */}
        <Grid item xs={12}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Ações Rápidas
            </Typography>
            <Grid container spacing={2}>
              <Grid item>
                <Button
                  variant="contained"
                  startIcon={<Add />}
                  onClick={() => window.location.href = '/medicoes/nova'}
                >
                  Registrar Medição
                </Button>
              </Grid>
              <Grid item>
                <Button
                  variant="outlined"
                  onClick={() => window.location.href = '/medicoes'}
                >
                  Ver Histórico
                </Button>
              </Grid>
              <Grid item>
                <Button
                  variant="outlined"
                  onClick={() => window.location.href = '/relatorios'}
                >
                  Gerar Relatório
                </Button>
              </Grid>
              <Grid item>
                <Button
                  variant="outlined"
                  onClick={() => window.location.href = '/ml/risco'}
                >
                  Ver Risco Cardiovascular
                </Button>
              </Grid>
              <Grid item>
                <Button
                  variant="outlined"
                  onClick={() => window.location.href = '/consultas/nova'}
                >
                  Agendar Consulta
                </Button>
              </Grid>
            </Grid>
          </Paper>
        </Grid>
      </Grid>
    </Container>
  );
};

export default Dashboard;