import React, { useState, useEffect } from 'react';
import {
  Container,
  Grid,
  Paper,
  Typography,
  Box,
  Button,
  IconButton,
  TextField,
  MenuItem,
  Card,
  CardContent,
  CardActions,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  LinearProgress,
  useTheme,
  Tabs,
  Tab,
  Alert
} from '@mui/material';
import {
  Add,
  Edit,
  Delete,
  ShowChart,
  TrendingUp,
  TrendingDown,
  AccessTime,
  Warning,
  CheckCircle,
  Refresh,
  FilterList,
  Download
} from '@mui/icons-material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { format, subDays, parseISO } from 'date-fns';
import { ptBR } from 'date-fns/locale';
import api from '../services/api';

const Medicoes = () => {
  const theme = useTheme();
  const [loading, setLoading] = useState(true);
  const [medicoes, setMedicoes] = useState([]);
  const [totalMedicoes, setTotalMedicoes] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [limite] = useState(10);
  const [filtros, setFiltros] = useState({
    tipo: '',
    dataInicio: null,
    dataFim: null
  });
  const [dialogAberto, setDialogAberto] = useState(false);
  const [novaMedicao, setNovaMedicao] = useState({
    tipo_medicao: 'pressao_arterial',
    pressao_sistolica: '',
    pressao_diastolica: '',
    frequencia_cardiaca_bpm: '',
    saturacao_oxigenio_percentual: '',
    peso_kg: '',
    observacoes: ''
  });
  const [abaAtiva, setAbaAtiva] = useState(0);
  const [estatisticas, setEstatisticas] = useState(null);
  const [graficoData, setGraficoData] = useState([]);

  useEffect(() => {
    carregarMedicoes();
    carregarEstatisticas();
    carregarDadosGrafico();
  }, [pagina, filtros]);

  const carregarMedicoes = async () => {
    try {
      setLoading(true);
      const params = {
        pagina,
        limite,
        ...filtros
      };
      
      const response = await api.get('/medicoes', { params });
      setMedicoes(response.data.medicoes);
      setTotalMedicoes(response.data.paginacao.total);
    } catch (error) {
      console.error('Erro ao carregar medições:', error);
    } finally {
      setLoading(false);
    }
  };

  const carregarEstatisticas = async () => {
    try {
      const response = await api.get('/medicoes/estatisticas/30');
      setEstatisticas(response.data);
    } catch (error) {
      console.error('Erro ao carregar estatísticas:', error);
    }
  };

  const carregarDadosGrafico = async () => {
    try {
      const dataInicio = format(subDays(new Date(), 7), 'yyyy-MM-dd');
      const params = {
        data_inicio: dataInicio,
        limite: 50
      };
      
      const response = await api.get('/medicoes', { params });
      
      // Processar dados para o gráfico
      const dadosProcessados = processarDadosGrafico(response.data.medicoes);
      setGraficoData(dadosProcessados);
    } catch (error) {
      console.error('Erro ao carregar dados do gráfico:', error);
    }
  };

  const processarDadosGrafico = (medicoes) => {
    const dadosPorDia = {};
    
    medicoes.forEach(medicao => {
      const data = format(parseISO(medicao.data_hora_medicao), 'dd/MM');
      
      if (!dadosPorDia[data]) {
        dadosPorDia[data] = {
          data,
          sistolica: [],
          diastolica: [],
          frequencia: []
        };
      }
      
      if (medicao.pressao_sistolica && medicao.pressao_diastolica) {
        dadosPorDia[data].sistolica.push(medicao.pressao_sistolica);
        dadosPorDia[data].diastolica.push(medicao.pressao_diastolica);
      }
      
      if (medicao.frequencia_cardiaca_bpm) {
        dadosPorDia[data].frequencia.push(medicao.frequencia_cardiaca_bpm);
      }
    });
    
    // Calcular médias por dia
    return Object.values(dadosPorDia).map(dia => ({
      data: dia.data,
      sistolica: dia.sistolica.length ? 
        Math.round(dia.sistolica.reduce((a, b) => a + b, 0) / dia.sistolica.length) : null,
      diastolica: dia.diastolica.length ? 
        Math.round(dia.diastolica.reduce((a, b) => a + b, 0) / dia.diastolica.length) : null,
      frequencia: dia.frequencia.length ? 
        Math.round(dia.frequencia.reduce((a, b) => a + b, 0) / dia.frequencia.length) : null
    })).filter(dia => dia.sistolica && dia.diastolica);
  };

  const handleSubmitMedicao = async () => {
    try {
      await api.post('/medicoes', novaMedicao);
      
      setDialogAberto(false);
      setNovaMedicao({
        tipo_medicao: 'pressao_arterial',
        pressao_sistolica: '',
        pressao_diastolica: '',
        frequencia_cardiaca_bpm: '',
        saturacao_oxigenio_percentual: '',
        peso_kg: '',
        observacoes: ''
      });
      
      carregarMedicoes();
      carregarEstatisticas();
      carregarDadosGrafico();
      
    } catch (error) {
      console.error('Erro ao registrar medição:', error);
    }
  };

  const classificarPressao = (sistolica, diastolica) => {
    if (!sistolica || !diastolica) return null;
    
    if (sistolica < 90 || diastolica < 60) {
      return { status: 'Hipotensão', cor: theme.palette.info.main };
    } else if (sistolica < 120 && diastolica < 80) {
      return { status: 'Normal', cor: theme.palette.success.main };
    } else if (sistolica < 130 && diastolica < 85) {
      return { status: 'Elevada', cor: theme.palette.warning.main };
    } else if (sistolica < 140 && diastolica < 90) {
      return { status: 'Hipertensão Estágio 1', cor: theme.palette.error.light };
    } else if (sistolica < 180 || diastolica < 120) {
      return { status: 'Hipertensão Estágio 2', cor: theme.palette.error.main };
    } else {
      return { status: 'Crise Hipertensiva', cor: theme.palette.error.dark };
    }
  };

  const renderizarStatus = (medicao) => {
    if (medicao.tipo_medicao === 'pressao_arterial') {
      const classificacao = classificarPressao(
        medicao.pressao_sistolica,
        medicao.pressao_diastolica
      );
      
      return (
        <Chip
          label={classificacao?.status}
          size="small"
          sx={{
            backgroundColor: classificacao?.cor,
            color: 'white'
          }}
        />
      );
    }
    
    return null;
  };

  return (
    <Container maxWidth="xl" sx={{ mt: 4, mb: 4 }}>
      {/* Cabeçalho */}
      <Paper sx={{ p: 3, mb: 3 }}>
        <Box display="flex" justifyContent="space-between" alignItems="center">
          <Box>
            <Typography variant="h4" gutterBottom>
              Medições de Saúde
            </Typography>
            <Typography variant="body1" color="textSecondary">
              Registre e acompanhe suas medições de saúde
            </Typography>
          </Box>
          <Button
            variant="contained"
            startIcon={<Add />}
            onClick={() => setDialogAberto(true)}
          >
            Nova Medição
          </Button>
        </Box>
      </Paper>

      {/* Abas */}
      <Paper sx={{ mb: 3 }}>
        <Tabs
          value={abaAtiva}
          onChange={(e, novaAba) => setAbaAtiva(novaAba)}
          indicatorColor="primary"
          textColor="primary"
        >
          <Tab label="Lista de Medições" />
          <Tab label="Estatísticas" />
          <Tab label="Gráficos" />
          <Tab label="Relatórios" />
        </Tabs>
      </Paper>

      {/* Conteúdo das Abas */}
      {abaAtiva === 0 && (
        <Grid container spacing={3}>
          {/* Filtros */}
          <Grid item xs={12}>
            <Paper sx={{ p: 2 }}>
              <Grid container spacing={2} alignItems="center">
                <Grid item xs={12} md={3}>
                  <TextField
                    select
                    fullWidth
                    label="Tipo de Medição"
                    value={filtros.tipo}
                    onChange={(e) => setFiltros({ ...filtros, tipo: e.target.value })}
                  >
                    <MenuItem value="">Todos</MenuItem>
                    <MenuItem value="pressao_arterial">Pressão Arterial</MenuItem>
                    <MenuItem value="glicemia">Glicemia</MenuItem>
                    <MenuItem value="frequencia_cardiaca">Frequência Cardíaca</MenuItem>
                    <MenuItem value="oximetria">Oximetria</MenuItem>
                    <MenuItem value="peso">Peso</MenuItem>
                  </TextField>
                </Grid>
                <Grid item xs={12} md={3}>
                  <DatePicker
                    label="Data Início"
                    value={filtros.dataInicio}
                    onChange={(data) => setFiltros({ ...filtros, dataInicio: data })}
                    renderInput={(params) => <TextField {...params} fullWidth />}
                  />
                </Grid>
                <Grid item xs={12} md={3}>
                  <DatePicker
                    label="Data Fim"
                    value={filtros.dataFim}
                    onChange={(data) => setFiltros({ ...filtros, dataFim: data })}
                    renderInput={(params) => <TextField {...params} fullWidth />}
                  />
                </Grid>
                <Grid item xs={12} md={3}>
                  <Box display="flex" gap={1}>
                    <Button
                      variant="outlined"
                      startIcon={<FilterList />}
                      onClick={carregarMedicoes}
                    >
                      Filtrar
                    </Button>
                    <Button
                      variant="outlined"
                      startIcon={<Refresh />}
                      onClick={() => {
                        setFiltros({
                          tipo: '',
                          dataInicio: null,
                          dataFim: null
                        });
                        setPagina(1);
                      }}
                    >
                      Limpar
                    </Button>
                  </Box>
                </Grid>
              </Grid>
            </Paper>
          </Grid>

          {/* Lista de Medições */}
          <Grid item xs={12}>
            <Paper>
              {loading ? (
                <LinearProgress />
              ) : (
                <>
                  <TableContainer>
                    <Table>
                      <TableHead>
                        <TableRow>
                          <TableCell>Data/Hora</TableCell>
                          <TableCell>Tipo</TableCell>
                          <TableCell>Valores</TableCell>
                          <TableCell>Status</TableCell>
                          <TableCell>Observações</TableCell>
                          <TableCell>Ações</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {medicoes.map((medicao) => (
                          <TableRow key={medicao.id}>
                            <TableCell>
                              {format(parseISO(medicao.data_hora_medicao), 'dd/MM/yyyy HH:mm', { locale: ptBR })}
                            </TableCell>
                            <TableCell>
                              <Chip
                                label={medicao.tipo_medicao.replace('_', ' ')}
                                size="small"
                                color="primary"
                                variant="outlined"
                              />
                            </TableCell>
                            <TableCell>
                              <Box>
                                {medicao.tipo_medicao === 'pressao_arterial' && (
                                  <Typography variant="body1" fontWeight="bold">
                                    {medicao.pressao_sistolica}/{medicao.pressao_diastolica} mmHg
                                  </Typography>
                                )}
                                {medicao.frequencia_cardiaca_bpm && (
                                  <Typography variant="body2" color="textSecondary">
                                    FC: {medicao.frequencia_cardiaca_bpm} bpm
                                  </Typography>
                                )}
                                {medicao.saturacao_oxigenio_percentual && (
                                  <Typography variant="body2" color="textSecondary">
                                    SpO₂: {medicao.saturacao_oxigenio_percentual}%
                                  </Typography>
                                )}
                                {medicao.peso_kg && (
                                  <Typography variant="body2" color="textSecondary">
                                    Peso: {medicao.peso_kg} kg
                                  </Typography>
                                )}
                              </Box>
                            </TableCell>
                            <TableCell>
                              {renderizarStatus(medicao)}
                            </TableCell>
                            <TableCell>
                              {medicao.observacoes ? (
                                <Typography variant="body2" noWrap>
                                  {medicao.observacoes}
                                </Typography>
                              ) : (
                                <Typography variant="body2" color="textSecondary">
                                  Nenhuma
                                </Typography>
                              )}
                            </TableCell>
                            <TableCell>
                              <Box display="flex" gap={1}>
                                <IconButton size="small" title="Editar">
                                  <Edit fontSize="small" />
                                </IconButton>
                                <IconButton size="small" color="error" title="Excluir">
                                  <Delete fontSize="small" />
                                </IconButton>
                              </Box>
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </TableContainer>
                  
                  {/* Paginação */}
                  <Box p={2} display="flex" justifyContent="space-between" alignItems="center">
                    <Typography variant="body2" color="textSecondary">
                      Mostrando {medicoes.length} de {totalMedicoes} medições
                    </Typography>
                    <Box display="flex" gap={1}>
                      <Button
                        variant="outlined"
                        size="small"
                        disabled={pagina === 1}
                        onClick={() => setPagina(pagina - 1)}
                      >
                        Anterior
                      </Button>
                      <Button
                        variant="outlined"
                        size="small"
                        disabled={pagina * limite >= totalMedicoes}
                        onClick={() => setPagina(pagina + 1)}
                      >
                        Próxima
                      </Button>
                    </Box>
                  </Box>
                </>
              )}
            </Paper>
          </Grid>
        </Grid>
      )}

      {abaAtiva === 1 && estatisticas && (
        <Grid container spacing={3}>
          {/* Cards de Estatísticas */}
          <Grid item xs={12} md={4}>
            <Card>
              <CardContent>
                <Typography color="textSecondary" gutterBottom>
                  Total de Medições
                </Typography>
                <Typography variant="h3">
                  {estatisticas.total_medicoes}
                </Typography>
                <Typography variant="body2" color="textSecondary">
                  últimos 30 dias
                </Typography>
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={4}>
            <Card>
              <CardContent>
                <Typography color="textSecondary" gutterBottom>
                  Pressão Arterial Média
                </Typography>
                {estatisticas.tipos_medicao?.pressao_arterial ? (
                  <>
                    <Typography variant="h3">
                      {estatisticas.tipos_medicao.pressao_arterial.sistolica_media}/
                      {estatisticas.tipos_medicao.pressao_arterial.diastolica_media}
                    </Typography>
                    <Typography variant="body2" color="textSecondary">
                      mmHg
                    </Typography>
                  </>
                ) : (
                  <Typography variant="body1">Sem dados suficientes</Typography>
                )}
              </CardContent>
            </Card>
          </Grid>

          <Grid item xs={12} md={4}>
            <Card>
              <CardContent>
                <Typography color="textSecondary" gutterBottom>
                  Compliance
                </Typography>
                <Typography variant="h3">
                  {estatisticas.compliance?.percentual || 0}%
                </Typography>
                <Typography variant="body2" color="textSecondary">
                  {estatisticas.compliance?.classificacao || 'N/A'}
                </Typography>
                <LinearProgress 
                  variant="determinate" 
                  value={estatisticas.compliance?.percentual || 0}
                  sx={{ mt: 2 }}
                />
              </CardContent>
            </Card>
          </Grid>

          {/* Detalhes por Tipo */}
          <Grid item xs={12}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>
                Análise por Tipo de Medição
              </Typography>
              <Grid container spacing={3}>
                {Object.entries(estatisticas.tipos_medicao || {}).map(([tipo, dados]) => (
                  <Grid item xs={12} md={6} key={tipo}>
                    <Card variant="outlined">
                      <CardContent>
                        <Typography variant="subtitle1" gutterBottom>
                          {tipo.replace('_', ' ').toUpperCase()}
                        </Typography>
                        <Grid container spacing={2}>
                          <Grid item xs={6}>
                            <Typography variant="body2" color="textSecondary">
                              Quantidade
                            </Typography>
                            <Typography variant="body1">
                              {dados.quantidade}
                            </Typography>
                          </Grid>
                          {dados.sistolica_media && (
                            <Grid item xs={6}>
                              <Typography variant="body2" color="textSecondary">
                                Média Sistólica
                              </Typography>
                              <Typography variant="body1">
                                {dados.sistolica_media} mmHg
                              </Typography>
                            </Grid>
                          )}
                          {dados.diastolica_media && (
                            <Grid item xs={6}>
                              <Typography variant="body2" color="textSecondary">
                                Média Diastólica
                              </Typography>
                              <Typography variant="body1">
                                {dados.diastolica_media} mmHg
                              </Typography>
                            </Grid>
                          )}
                          {dados.jejum_media && (
                            <Grid item xs={6}>
                              <Typography variant="body2" color="textSecondary">
                                Glicemia Média
                              </Typography>
                              <Typography variant="body1">
                                {dados.jejum_media} mg/dL
                              </Typography>
                            </Grid>
                          )}
                        </Grid>
                      </CardContent>
                    </Card>
                  </Grid>
                ))}
              </Grid>
            </Paper>
          </Grid>
        </Grid>
      )}

      {abaAtiva === 2 && (
        <Grid container spacing={3}>
          <Grid item xs={12}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>
                Tendência da Pressão Arterial (Últimos 7 dias)
              </Typography>
              <Box height={400}>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={graficoData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="data" />
                    <YAxis 
                      label={{ 
                        value: 'mmHg', 
                        angle: -90, 
                        position: 'insideLeft' 
                      }}
                    />
                    <Tooltip />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="sistolica"
                      stroke={theme.palette.error.main}
                      name="Sistólica"
                      strokeWidth={2}
                      dot={{ r: 4 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="diastolica"
                      stroke={theme.palette.info.main}
                      name="Diastólica"
                      strokeWidth={2}
                      dot={{ r: 4 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </Box>
            </Paper>
          </Grid>

          <Grid item xs={12} md={6}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>
                Distribuição das Medições
              </Typography>
              <Box height={300}>
                {/* Aqui iria um gráfico de pizza ou barras */}
              </Box>
            </Paper>
          </Grid>

          <Grid item xs={12} md={6}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>
                Frequência Cardíaca
              </Typography>
              <Box height={300}>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={graficoData.filter(d => d.frequencia)}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="data" />
                    <YAxis 
                      label={{ 
                        value: 'bpm', 
                        angle: -90, 
                        position: 'insideLeft' 
                      }}
                    />
                    <Tooltip />
                    <Line
                      type="monotone"
                      dataKey="frequencia"
                      stroke={theme.palette.success.main}
                      name="Frequência Cardíaca"
                      strokeWidth={2}
                      dot={{ r: 4 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </Box>
            </Paper>
          </Grid>
        </Grid>
      )}

      {abaAtiva === 3 && (
        <Paper sx={{ p: 3 }}>
          <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
            <Typography variant="h6">
              Relatórios
            </Typography>
            <Button
              variant="contained"
              startIcon={<Download />}
            >
              Exportar Relatório
            </Button>
          </Box>
          
          <Grid container spacing={3}>
            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Typography variant="subtitle1" gutterBottom>
                    Relatório Diário
                  </Typography>
                  <Typography variant="body2" color="textSecondary" paragraph>
                    Resumo completo das medições do dia
                  </Typography>
                  <Button
                    variant="outlined"
                    fullWidth
                    onClick={() => window.location.href = '/relatorios/diario'}
                  >
                    Gerar
                  </Button>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Typography variant="subtitle1" gutterBottom>
                    Relatório Semanal
                  </Typography>
                  <Typography variant="body2" color="textSecondary" paragraph>
                    Análise de tendências da semana
                  </Typography>
                  <Button
                    variant="outlined"
                    fullWidth
                    onClick={() => window.location.href = '/relatorios/semanal'}
                  >
                    Gerar
                  </Button>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={4}>
              <Card>
                <CardContent>
                  <Typography variant="subtitle1" gutterBottom>
                    Relatório Mensal
                  </Typography>
                  <Typography variant="body2" color="textSecondary" paragraph>
                    Estatísticas e progresso mensal
                  </Typography>
                  <Button
                    variant="outlined"
                    fullWidth
                    onClick={() => window.location.href = '/relatorios/mensal'}
                  >
                    Gerar
                  </Button>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        </Paper>
      )}

      {/* Diálogo para Nova Medição */}
      <Dialog open={dialogAberto} onClose={() => setDialogAberto(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Nova Medição</DialogTitle>
        <DialogContent>
          <Grid container spacing={2} sx={{ mt: 1 }}>
            <Grid item xs={12}>
              <TextField
                select
                fullWidth
                label="Tipo de Medição"
                value={novaMedicao.tipo_medicao}
                onChange={(e) => setNovaMedicao({ ...novaMedicao, tipo_medicao: e.target.value })}
              >
                <MenuItem value="pressao_arterial">Pressão Arterial</MenuItem>
                <MenuItem value="glicemia">Glicemia</MenuItem>
                <MenuItem value="frequencia_cardiaca">Frequência Cardíaca</MenuItem>
                <MenuItem value="oximetria">Oximetria</MenuItem>
                <MenuItem value="peso">Peso</MenuItem>
                <MenuItem value="completa">Completa</MenuItem>
              </TextField>
            </Grid>

            {novaMedicao.tipo_medicao === 'pressao_arterial' && (
              <>
                <Grid item xs={6}>
                  <TextField
                    fullWidth
                    label="Pressão Sistólica"
                    type="number"
                    value={novaMedicao.pressao_sistolica}
                    onChange={(e) => setNovaMedicao({ ...novaMedicao, pressao_sistolica: e.target.value })}
                    helperText="mmHg"
                  />
                </Grid>
                <Grid item xs={6}>
                  <TextField
                    fullWidth
                    label="Pressão Diastólica"
                    type="number"
                    value={novaMedicao.pressao_diastolica}
                    onChange={(e) => setNovaMedicao({ ...novaMedicao, pressao_diastolica: e.target.value })}
                    helperText="mmHg"
                  />
                </Grid>
              </>
            )}

            <Grid item xs={6}>
              <TextField
                fullWidth
                label="Frequência Cardíaca"
                type="number"
                value={novaMedicao.frequencia_cardiaca_bpm}
                onChange={(e) => setNovaMedicao({ ...novaMedicao, frequencia_cardiaca_bpm: e.target.value })}
                helperText="bpm"
              />
            </Grid>

            <Grid item xs={6}>
              <TextField
                fullWidth
                label="Saturação de Oxigênio"
                type="number"
                value={novaMedicao.saturacao_oxigenio_percentual}
                onChange={(e) => setNovaMedicao({ ...novaMedicao, saturacao_oxigenio_percentual: e.target.value })}
                helperText="%"
              />
            </Grid>

            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Peso"
                type="number"
                value={novaMedicao.peso_kg}
                onChange={(e) => setNovaMedicao({ ...novaMedicao, peso_kg: e.target.value })}
                helperText="kg"
              />
            </Grid>

            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Observações"
                multiline
                rows={3}
                value={novaMedicao.observacoes}
                onChange={(e) => setNovaMedicao({ ...novaMedicao, observacoes: e.target.value })}
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogAberto(false)}>Cancelar</Button>
          <Button onClick={handleSubmitMedicao} variant="contained">
            Registrar
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default Medicoes;