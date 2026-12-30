// Called only on descendants of the registered player banner.
// The portrait, bar and player name are separate meshes.
inline bool drawPlayerBanner(unsigned count, bool packed, float* v, bool inset, float* matrix){
    if(count==24)return true; // skip the obsolete portrait in every layout
    if(packed || !v)return false;
    if(count==4 && inset){
        // The name plane centre includes its local -0.075964 translation.
        // Measure in units of the plane width so the scene's scale cancels.
        constexpr float offset=float((.0267111063-(.1562178787-.07596355))/.3031439073);
        const float dx=(v[0]-v[6])*offset;
        matrix[3]+=matrix[0]*dx;
        matrix[7]+=matrix[4]*dx;
    }else if(count==16 && v[0]>0 && v[18]<0 && v[6]<v[0]){
        const float left=v[18],sum=left+v[0];
        for(int i=1;i<6;++i)v[18+3*i]=inset?sum-v[3*i]:left;
        v[42]=inset?sum-v[39]:left;
    }
    return false;
}
