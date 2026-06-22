#include <stdio.h>
#include "hocdec.h"
extern int nrnmpi_myid;
extern int nrn_nobanner_;

extern "C" void _Golgi_NaR_reg(void);
extern "C" void _Ih_reg(void);
extern "C" void _Kv1_reg(void);
extern "C" void _NaTa_t_reg(void);
extern "C" void _kv31_reg(void);
extern "C" void _leak_reg(void);
extern "C" void _na_resurgent_reg(void);
extern "C" void _nat_reg(void);

extern "C" void modl_reg() {
  if (!nrn_nobanner_) if (nrnmpi_myid < 1) {
    fprintf(stderr, "Additional mechanisms from files\n");
    fprintf(stderr, " \"Golgi_NaR.mod\"");
    fprintf(stderr, " \"Ih.mod\"");
    fprintf(stderr, " \"Kv1.mod\"");
    fprintf(stderr, " \"NaTa_t.mod\"");
    fprintf(stderr, " \"kv31.mod\"");
    fprintf(stderr, " \"leak.mod\"");
    fprintf(stderr, " \"na_resurgent.mod\"");
    fprintf(stderr, " \"nat.mod\"");
    fprintf(stderr, "\n");
  }
  _Golgi_NaR_reg();
  _Ih_reg();
  _Kv1_reg();
  _NaTa_t_reg();
  _kv31_reg();
  _leak_reg();
  _na_resurgent_reg();
  _nat_reg();
}
