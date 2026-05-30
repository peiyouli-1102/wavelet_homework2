cmake_minimum_required(VERSION 3.16)
project(WaveletImageProcessor VERSION 1.0.0 LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Find dependencies
find_package(OpenCV REQUIRED)
find_package(glfw3 REQUIRED)
find_package(OpenGL REQUIRED)
find_package(Threads REQUIRED)   # 线程支持，替代 pthread

# GLAD
add_library(glad STATIC glad/src/glad.c)
target_include_directories(glad PUBLIC glad/include)

# ImGui
set(IMGUI_DIR ${CMAKE_CURRENT_SOURCE_DIR}/imgui)
add_library(imgui STATIC
    ${IMGUI_DIR}/imgui.cpp
    ${IMGUI_DIR}/imgui_draw.cpp
    ${IMGUI_DIR}/imgui_widgets.cpp
    ${IMGUI_DIR}/imgui_tables.cpp
    ${IMGUI_DIR}/imgui_demo.cpp
    ${IMGUI_DIR}/backends/imgui_impl_glfw.cpp
    ${IMGUI_DIR}/backends/imgui_impl_opengl3.cpp
)
target_include_directories(imgui PUBLIC
    ${IMGUI_DIR}
    ${IMGUI_DIR}/backends
    glad/include
)
target_link_libraries(imgui PUBLIC glfw)

# Wavelet App source files
file(GLOB APP_SOURCES
    src/*.cpp
    src/*.c
)

# Wavelib (external wavelet library)
set(WAVELIB_DIR ${CMAKE_CURRENT_SOURCE_DIR}/vendor/wavelib)
add_library(wavelib STATIC
    ${WAVELIB_DIR}/src/conv.c
    ${WAVELIB_DIR}/src/cwt.c
    ${WAVELIB_DIR}/src/cwtmath.c
    ${WAVELIB_DIR}/src/hsfft.c
    ${WAVELIB_DIR}/src/real.c
    ${WAVELIB_DIR}/src/wavefilt.c
    ${WAVELIB_DIR}/src/wavefunc.c
    ${WAVELIB_DIR}/src/wavelib.c
    ${WAVELIB_DIR}/src/wtmath.c
)
target_include_directories(wavelib
    PUBLIC  ${WAVELIB_DIR}/header
    PRIVATE ${WAVELIB_DIR}/src
)
# wavelib uses math functions (pow, sqrt, etc.)
if(UNIX)
    target_link_libraries(wavelib PUBLIC m)
endif()

# Main executable
add_executable(wavelet_app ${APP_SOURCES})
target_link_libraries(wavelet_app
    ${OpenCV_LIBS}
    glfw
    OpenGL::GL
    glad
    imgui
    wavelib
    Threads::Threads    # 跨平台线程库
)
