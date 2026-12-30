// At the near plane, translate each point by a constant fraction of its
// own depth. Perspective division then gives the same shift for every
// layer, including the hands and countdown. The display rotation is about Z.
inline void shiftHud(float* matrix,const float* rotation,int side,float tanX,float tanY){
    constexpr float stockX=0.493145426f; // tan(52.5 degrees / 2)
    constexpr float stockY=0.700207538f; // tan(70 degrees / 2)
    const float x=side*(tanX-stockX), y=tanY-stockY;
    const float dx=rotation[0]*x+rotation[1]*y;
    const float dy=rotation[3]*x+rotation[4]*y;
    for(int i=0;i<4;++i){
        matrix[i]   -= dx*matrix[8+i];
        matrix[i+4] -= dy*matrix[8+i];
    }
}
