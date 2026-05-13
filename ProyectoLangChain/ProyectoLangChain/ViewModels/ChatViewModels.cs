using ProyectoLangChain.Models;
using System.Collections.ObjectModel;
using System.ComponentModel;
using System.Net.Http.Json;
using System.Runtime.CompilerServices;
using System.Windows.Input;
using ProyectoLangChain.Models;

namespace ProyectoLangChain.ViewModels
{
    public class ChatViewModel : INotifyPropertyChanged
    {
        private readonly HttpClient _httpClient;
        private string _threadId = null;
        private string _textoEntrada;

        // Lista de mensajes que se mostrará automáticamente en la pantalla
        public ObservableCollection<ChatMessage> Mensajes { get; set; }

        public string TextoEntrada
        {
            get => _textoEntrada;
            set { _textoEntrada = value; OnPropertyChanged(); }
        }

        public ICommand EnviarMensajeCommand { get; }

        public ChatViewModel()
        {
            _httpClient = new HttpClient();
            Mensajes = new ObservableCollection<ChatMessage>();
            EnviarMensajeCommand = new Command(async () => await EnviarMensajeAsync());

            // Mensaje de bienvenida inicial
            Mensajes.Add(new ChatMessage { Texto = "🤖 Hola, soy tu agente RPA. ¿Qué producto quieres registrar?", EsUsuario = false });
        }

        private async Task EnviarMensajeAsync()
        {
            if (string.IsNullOrWhiteSpace(TextoEntrada)) return;

            // 1. Añadimos el mensaje del usuario a la pantalla
            string mensajeUsuario = TextoEntrada;
            Mensajes.Add(new ChatMessage { Texto = "Tú: " + mensajeUsuario, EsUsuario = true });
            TextoEntrada = string.Empty; // Limpiamos la caja de texto

            try
            {
                // 2. Preparamos el paquete para enviarlo a FastAPI
                var request = new ChatRequest
                {
                    mensaje = mensajeUsuario,
                    thread_id = _threadId
                };

                // NOTA: Si usas emulador Android, cambia localhost por 10.0.2.2
                var response = await _httpClient.PostAsJsonAsync("http://localhost:8000/chat", request);

                if (response.IsSuccessStatusCode)
                {
                    // 3. Leemos la respuesta del Agente
                    var chatResponse = await response.Content.ReadFromJsonAsync<ChatResponse>();

                    // Guardamos el thread_id para mantener la memoria en la próxima pregunta
                    _threadId = chatResponse.thread_id;

                    Mensajes.Add(new ChatMessage { Texto = "🤖 Agente: " + chatResponse.respuesta, EsUsuario = false });
                }
                else
                {
                    Mensajes.Add(new ChatMessage { Texto = "❌ Error al conectar con el agente.", EsUsuario = false });
                }
            }
            catch (Exception ex)
            {
                Mensajes.Add(new ChatMessage { Texto = "❌ Excepción: " + ex.Message, EsUsuario = false });
            }
        }

        public event PropertyChangedEventHandler PropertyChanged;
        protected void OnPropertyChanged([CallerMemberName] string propertyName = null)
        {
            PropertyChanged?.Invoke(this, new PropertyChangedEventArgs(propertyName));
        }
    }
}