"""
Punto de entrada de la aplicación
Ejecuta el servidor Flask
"""
from app import create_app

app = create_app()

if __name__ == '__main__':
    print("\n" + "="*60)
    print("  Sistema de Reconocimiento Facial - MVP")
    print("="*60)
    print("\n  Servidor iniciando en: http://localhost:5000")
    print("\n  Endpoints API disponibles:")
    print("  - GET  /api/faces          : Listar rostros")
    print("  - POST /api/faces          : Agregar rostro")
    print("  - DELETE /api/faces/<id>   : Eliminar rostro")
    print("  - POST /api/recognize      : Reconocer rostro")
    print("  - GET  /api/stats          : Estadísticas")
    print("\n" + "="*60 + "\n")

    app.run(debug=True, host='0.0.0.0', port=5000)
