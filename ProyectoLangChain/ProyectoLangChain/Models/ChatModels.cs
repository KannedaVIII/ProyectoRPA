using System;
using System.Collections.Generic;
using System.Text;

namespace ProyectoLangChain.Models
{
    public class ChatRequest
    {
        public string mensaje { get; set; }
        public string thread_id { get; set; }
    }

    // Lo que recibimos de Python
    public class ChatResponse
    {
        public string respuesta { get; set; }
        public string thread_id { get; set; }
    }

    // Lo que mostramos en la pantalla del móvil/PC
    public class ChatMessage
    {
        public string Texto { get; set; }
        public bool EsUsuario { get; set; } // true si lo envías tú, false si es el agente
    }
}
