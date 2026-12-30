    // Apply display.py's layout math to the matching reference profile.
    // The fixed menu helpers come from 720p, classic frame helpers from
    // 800x600 or the wide-immediate 5760x4320 template.
    inline int rounded(double n){return int(std::nearbyint(n));}
    inline Choice reference(Choice m){
        if(m.frame==1){
            int center=int(m.height/2)-(rounded(m.height*581./600)-rounded(m.height*18./600))/2;
            return center>127?Choice{5760,4320,1}:Choice{800,600,1};
        }
        return m.width==1920&&m.height==1080?Choice{1920,1080,0}:Choice{1280,720,0};
    }
    inline void resizeProfile(Bytes& bytes,Choice m){
        const auto ref=reference(m);

        auto put=[&](unsigned address,auto value){
            size_t pos=0;
            for(auto r:liveRanges){
                if(address>=r.start&&address+sizeof(value)<=r.end){
                    std::memcpy(bytes.data()+pos+address-r.start,&value,sizeof(value));
                    return;
                }
                pos+=r.end-r.start;
            }
        };
        // All templates share the original Plus HUD coordinates.
        for(auto p:{0xbda0,0x12dac,0x1320d})put(p,.35f);
        for(auto p:{0xbd9b,0x13208,0x12da7})put(p,.575f);
        put(0xfcdb,-.30f);put(0xfcd6,.60f);
        put(0x13340,-.055f);put(0x13352,-.055f);
        if(ref.width==m.width&&ref.height==m.height)return;
        auto word=[&](unsigned p,int v){put(p,uint16_t(v));};
        const int w=m.width,h=m.height,x=w/2,y=h/2,ui=std::min(h,2*w);
        const int half=std::min(rounded(h/4.),9*w/20),top=rounded(h*564./720);
        const int bottom=top+rounded(h*19./720),step=rounded(50.*ui/720);
        word(0x34cf,x-half);word(0x34df,x+half);word(0x34d7,top);word(0x34e7,bottom);
        word(0x34f5,x-half+1);word(0x34fd,top+1);word(0x3524,bottom-1);
        word(0x3b16,x);word(0x3c46,x);word(0x3b3b,y);
        put(0xa93fc,float(x-half+1));put(0xa9400,float((2*half-2)/100.+.000002));
        for(auto p:{0x3b87,0x3ba9,0x3bcb})word(p,y-2*step);
        for(auto p:{0x3bed,0x3c07})word(p,y-step);
        for(auto i:{8,17,37,46,63,82,107})put(0xa8600+i,(ui*65536+719)/720);
        put(0xa8600+124,ui);put(0xa8600+180,step);
        word(0x683be,w);word(0x3f78e,w);word(0x683c7,h);word(0x3f798,h);
        int vw=w,vh=h;
        if(m.frame==1){
            auto sx=[&](int n){return rounded(n*w/800.);};
            auto sy=[&](int n){return rounded(n*h/600.);};
            vw=sx(611)-sx(189);vh=sy(581)-sy(18);
            const int center=y-vh/2;
            for(auto p:{0x39ed,0x3ffd1,0x3fa2c})word(p,sx(189));
            for(auto p:{0x39f5,0x3ffd9})word(p,sy(18));
            put(0x3fa36,uint8_t(center));
            int preview=0xa8800;
            if(center>127){
                put(0xa8802,sx(189));put(0xa8807,center);preview+=16;
            }else{
                put(0x3fad8,sx(189));put(0x3fade,uint8_t(center));
            }
            for(int v:{sy(510),sx(779),sy(314),sx(629)}){
                put(preview+17,v);preview+=5;
            }
        }else{
            const double pi=std::acos(-1.),ratio=double(w)/h,stock=422./563;
            const double aspect=std::max(ratio,stock),slope=std::tan(26.25*pi/180)*563/422;
            put(0x3f746,float(360/pi*std::atan(slope*aspect)));
            const double vertical=std::tan(35*pi/180)*aspect/ratio;
            put(0x3f74b,float(360/pi*std::atan(vertical)));
        }
        for(auto p:{0x39fd,0x3ffe1,0x3f711})word(p,vw);
        for(auto p:{0x3a05,0x3ffe9,0x3f70c})word(p,vh);
    }
