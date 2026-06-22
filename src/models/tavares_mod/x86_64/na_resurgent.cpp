/* Created by Language version: 7.7.0 */
/* VECTORIZED */
#define NRN_VECTORIZED 1
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include "mech_api.h"
#undef PI
#define nil 0
#define _pval pval
// clang-format off
#include "md1redef.h"
#include "section_fwd.hpp"
#include "nrniv_mf.h"
#include "md2redef.h"
#include "nrnconf.h"
// clang-format on
#include "neuron/cache/mechanism_range.hpp"
static constexpr auto number_of_datum_variables = 3;
static constexpr auto number_of_floating_point_variables = 15;
namespace {
template <typename T>
using _nrn_mechanism_std_vector = std::vector<T>;
using _nrn_model_sorted_token = neuron::model_sorted_token;
using _nrn_mechanism_cache_range = neuron::cache::MechanismRange<number_of_floating_point_variables, number_of_datum_variables>;
using _nrn_mechanism_cache_instance = neuron::cache::MechanismInstance<number_of_floating_point_variables, number_of_datum_variables>;
using _nrn_non_owning_id_without_container = neuron::container::non_owning_identifier_without_container;
template <typename T>
using _nrn_mechanism_field = neuron::mechanism::field<T>;
template <typename... Args>
void _nrn_mechanism_register_data_fields(Args&&... args) {
  neuron::mechanism::register_data_fields(std::forward<Args>(args)...);
}
}
 
#if !NRNGPU
#undef exp
#define exp hoc_Exp
#if NRN_ENABLE_ARCH_INDEP_EXP_POW
#undef pow
#define pow hoc_pow
#endif
#endif
 
#define nrn_init _nrn_init__na_resurgent
#define _nrn_initial _nrn_initial__na_resurgent
#define nrn_cur _nrn_cur__na_resurgent
#define _nrn_current _nrn_current__na_resurgent
#define nrn_jacob _nrn_jacob__na_resurgent
#define nrn_state _nrn_state__na_resurgent
#define _net_receive _net_receive__na_resurgent 
#define rates rates__na_resurgent 
#define states states__na_resurgent 
 
#define _threadargscomma_ _ml, _iml, _ppvar, _thread, _globals, _nt,
#define _threadargsprotocomma_ Memb_list* _ml, size_t _iml, Datum* _ppvar, Datum* _thread, double* _globals, NrnThread* _nt,
#define _internalthreadargsprotocomma_ _nrn_mechanism_cache_range* _ml, size_t _iml, Datum* _ppvar, Datum* _thread, double* _globals, NrnThread* _nt,
#define _threadargs_ _ml, _iml, _ppvar, _thread, _globals, _nt
#define _threadargsproto_ Memb_list* _ml, size_t _iml, Datum* _ppvar, Datum* _thread, double* _globals, NrnThread* _nt
#define _internalthreadargsproto_ _nrn_mechanism_cache_range* _ml, size_t _iml, Datum* _ppvar, Datum* _thread, double* _globals, NrnThread* _nt
 	/*SUPPRESS 761*/
	/*SUPPRESS 762*/
	/*SUPPRESS 763*/
	/*SUPPRESS 765*/
	 extern double *hoc_getarg(int);
 
#define t _nt->_t
#define dt _nt->_dt
#define gnabar _ml->template fpfield<0>(_iml)
#define gnabar_columnindex 0
#define ina _ml->template fpfield<1>(_iml)
#define ina_columnindex 1
#define g _ml->template fpfield<2>(_iml)
#define g_columnindex 2
#define s_inf _ml->template fpfield<3>(_iml)
#define s_inf_columnindex 3
#define f_inf _ml->template fpfield<4>(_iml)
#define f_inf_columnindex 4
#define tau_s _ml->template fpfield<5>(_iml)
#define tau_s_columnindex 5
#define tau_f _ml->template fpfield<6>(_iml)
#define tau_f_columnindex 6
#define s _ml->template fpfield<7>(_iml)
#define s_columnindex 7
#define f _ml->template fpfield<8>(_iml)
#define f_columnindex 8
#define ena _ml->template fpfield<9>(_iml)
#define ena_columnindex 9
#define tcorr _ml->template fpfield<10>(_iml)
#define tcorr_columnindex 10
#define Ds _ml->template fpfield<11>(_iml)
#define Ds_columnindex 11
#define Df _ml->template fpfield<12>(_iml)
#define Df_columnindex 12
#define v _ml->template fpfield<13>(_iml)
#define v_columnindex 13
#define _g _ml->template fpfield<14>(_iml)
#define _g_columnindex 14
#define _ion_ena *(_ml->dptr_field<0>(_iml))
#define _p_ion_ena static_cast<neuron::container::data_handle<double>>(_ppvar[0])
#define _ion_ina *(_ml->dptr_field<1>(_iml))
#define _p_ion_ina static_cast<neuron::container::data_handle<double>>(_ppvar[1])
#define _ion_dinadv *(_ml->dptr_field<2>(_iml))
 /* Thread safe. No static _ml, _iml or _ppvar. */
 static int hoc_nrnpointerindex =  -1;
 static _nrn_mechanism_std_vector<Datum> _extcall_thread;
 static Prop* _extcall_prop;
 /* _prop_id kind of shadows _extcall_prop to allow validity checking. */
 static _nrn_non_owning_id_without_container _prop_id{};
 /* external NEURON variables */
 extern double celsius;
 /* declaration of user functions */
 static void _hoc_linoid(void);
 static void _hoc_rates(void);
 static int _mechtype;
extern void _nrn_cacheloop_reg(int, int);
extern void hoc_register_limits(int, HocParmLimits*);
extern void hoc_register_units(int, HocParmUnits*);
extern void nrn_promote(Prop*, int, int);
 
#define NMODL_TEXT 1
#if NMODL_TEXT
static void register_nmodl_text_and_filename(int mechtype);
#endif
 static void _hoc_setdata();
 /* connect user functions to hoc names */
 static VoidFunc hoc_intfunc[] = {
 {"setdata_na_resurgent", _hoc_setdata},
 {"linoid_na_resurgent", _hoc_linoid},
 {"rates_na_resurgent", _hoc_rates},
 {0, 0}
};
 
/* Direct Python call wrappers to density mechanism functions.*/
 static double _npy_linoid(Prop*);
 static double _npy_rates(Prop*);
 
static NPyDirectMechFunc npy_direct_func_proc[] = {
 {"linoid", _npy_linoid},
 {"rates", _npy_rates},
 {0, 0}
};
#define linoid linoid_na_resurgent
 extern double linoid( _internalthreadargsprotocomma_ double , double );
 /* declare global and static user variables */
 #define gind 0
 #define _gth 0
#define Abeta_f Abeta_f_na_resurgent
 double Abeta_f = 0.01014;
#define Aalpha_f Aalpha_f_na_resurgent
 double Aalpha_f = 0.31836;
#define Abeta_s Abeta_s_na_resurgent
 double Abeta_s = 0.05;
#define Aalpha_s Aalpha_s_na_resurgent
 double Aalpha_s = -0.00493;
#define Kbeta_f Kbeta_f_na_resurgent
 double Kbeta_f = 16.0538;
#define Kalpha_f Kalpha_f_na_resurgent
 double Kalpha_f = -62.5262;
#define Kbeta_s Kbeta_s_na_resurgent
 double Kbeta_s = 0.10818;
#define Kalpha_s Kalpha_s_na_resurgent
 double Kalpha_s = -1;
#define Q10 Q10_na_resurgent
 double Q10 = 3;
#define Shiftbeta_s Shiftbeta_s_na_resurgent
 double Shiftbeta_s = 0.04752;
#define Shiftalpha_s Shiftalpha_s_na_resurgent
 double Shiftalpha_s = 8e-05;
#define V0beta_f V0beta_f_na_resurgent
 double V0beta_f = -83.3332;
#define V0alpha_f V0alpha_f_na_resurgent
 double V0alpha_f = -80;
#define V0beta_s V0beta_s_na_resurgent
 double V0beta_s = 43.9749;
#define V0alpha_s V0alpha_s_na_resurgent
 double V0alpha_s = -4.48754;
 /* some parameters have upper and lower limits */
 static HocParmLimits _hoc_parm_limits[] = {
 {0, 0, 0}
};
 static HocParmUnits _hoc_parm_units[] = {
 {"Aalpha_s_na_resurgent", "/ms"},
 {"V0alpha_s_na_resurgent", "mV"},
 {"Kalpha_s_na_resurgent", "mV"},
 {"Shiftalpha_s_na_resurgent", "/ms"},
 {"Abeta_s_na_resurgent", "/ms"},
 {"V0beta_s_na_resurgent", "mV"},
 {"Kbeta_s_na_resurgent", "mV"},
 {"Shiftbeta_s_na_resurgent", "/ms"},
 {"Aalpha_f_na_resurgent", "/ms"},
 {"V0alpha_f_na_resurgent", "mV"},
 {"Kalpha_f_na_resurgent", "mV"},
 {"Abeta_f_na_resurgent", "/ms"},
 {"V0beta_f_na_resurgent", "mV"},
 {"Kbeta_f_na_resurgent", "mV"},
 {"Q10_na_resurgent", "1"},
 {"gnabar_na_resurgent", "mho/cm2"},
 {"ina_na_resurgent", "mA/cm2"},
 {"g_na_resurgent", "mho/cm2"},
 {"tau_s_na_resurgent", "ms"},
 {"tau_f_na_resurgent", "ms"},
 {0, 0}
};
 static double delta_t = 0.01;
 static double f0 = 0;
 static double s0 = 0;
 /* connect global user variables to hoc */
 static DoubScal hoc_scdoub[] = {
 {"Aalpha_s_na_resurgent", &Aalpha_s_na_resurgent},
 {"V0alpha_s_na_resurgent", &V0alpha_s_na_resurgent},
 {"Kalpha_s_na_resurgent", &Kalpha_s_na_resurgent},
 {"Shiftalpha_s_na_resurgent", &Shiftalpha_s_na_resurgent},
 {"Abeta_s_na_resurgent", &Abeta_s_na_resurgent},
 {"V0beta_s_na_resurgent", &V0beta_s_na_resurgent},
 {"Kbeta_s_na_resurgent", &Kbeta_s_na_resurgent},
 {"Shiftbeta_s_na_resurgent", &Shiftbeta_s_na_resurgent},
 {"Aalpha_f_na_resurgent", &Aalpha_f_na_resurgent},
 {"V0alpha_f_na_resurgent", &V0alpha_f_na_resurgent},
 {"Kalpha_f_na_resurgent", &Kalpha_f_na_resurgent},
 {"Abeta_f_na_resurgent", &Abeta_f_na_resurgent},
 {"V0beta_f_na_resurgent", &V0beta_f_na_resurgent},
 {"Kbeta_f_na_resurgent", &Kbeta_f_na_resurgent},
 {"Q10_na_resurgent", &Q10_na_resurgent},
 {0, 0}
};
 static DoubVec hoc_vdoub[] = {
 {0, 0, 0}
};
 static double _sav_indep;
 extern void _nrn_setdata_reg(int, void(*)(Prop*));
 static void _setdata(Prop* _prop) {
 _extcall_prop = _prop;
 _prop_id = _nrn_get_prop_id(_prop);
 }
 static void _hoc_setdata() {
 Prop *_prop, *hoc_getdata_range(int);
 _prop = hoc_getdata_range(_mechtype);
   _setdata(_prop);
 hoc_retpushx(1.);
}
 static void nrn_alloc(Prop*);
static void nrn_init(_nrn_model_sorted_token const&, NrnThread*, Memb_list*, int);
static void nrn_state(_nrn_model_sorted_token const&, NrnThread*, Memb_list*, int);
 static void nrn_cur(_nrn_model_sorted_token const&, NrnThread*, Memb_list*, int);
static void nrn_jacob(_nrn_model_sorted_token const&, NrnThread*, Memb_list*, int);
 
static int _ode_count(int);
static void _ode_map(Prop*, int, neuron::container::data_handle<double>*, neuron::container::data_handle<double>*, double*, int);
static void _ode_spec(_nrn_model_sorted_token const&, NrnThread*, Memb_list*, int);
static void _ode_matsol(_nrn_model_sorted_token const&, NrnThread*, Memb_list*, int);
 
#define _cvode_ieq _ppvar[3].literal_value<int>()
 static void _ode_matsol_instance1(_internalthreadargsproto_);
 /* connect range variables in _p that hoc is supposed to know about */
 static const char *_mechanism[] = {
 "7.7.0",
"na_resurgent",
 "gnabar_na_resurgent",
 0,
 "ina_na_resurgent",
 "g_na_resurgent",
 "s_inf_na_resurgent",
 "f_inf_na_resurgent",
 "tau_s_na_resurgent",
 "tau_f_na_resurgent",
 0,
 "s_na_resurgent",
 "f_na_resurgent",
 0,
 0};
 static Symbol* _na_sym;
 
 /* Used by NrnProperty */
 static _nrn_mechanism_std_vector<double> _parm_default{
     0.0017, /* gnabar */
 }; 
 
 
extern Prop* need_memb(Symbol*);
static void nrn_alloc(Prop* _prop) {
  Prop *prop_ion{};
  Datum *_ppvar{};
   _ppvar = nrn_prop_datum_alloc(_mechtype, 4, _prop);
    _nrn_mechanism_access_dparam(_prop) = _ppvar;
     _nrn_mechanism_cache_instance _ml_real{_prop};
    auto* const _ml = &_ml_real;
    size_t const _iml{};
    assert(_nrn_mechanism_get_num_vars(_prop) == 15);
 	/*initialize range parameters*/
 	gnabar = _parm_default[0]; /* 0.0017 */
 	 assert(_nrn_mechanism_get_num_vars(_prop) == 15);
 	_nrn_mechanism_access_dparam(_prop) = _ppvar;
 	/*connect ionic variables to this model*/
 prop_ion = need_memb(_na_sym);
 nrn_promote(prop_ion, 0, 1);
 	_ppvar[0] = _nrn_mechanism_get_param_handle(prop_ion, 0); /* ena */
 	_ppvar[1] = _nrn_mechanism_get_param_handle(prop_ion, 3); /* ina */
 	_ppvar[2] = _nrn_mechanism_get_param_handle(prop_ion, 4); /* _ion_dinadv */
 
}
 static void _initlists();
  /* some states have an absolute tolerance */
 static Symbol** _atollist;
 static HocStateTolerance _hoc_state_tol[] = {
 {0, 0}
};
 static void _thread_mem_init(Datum*);
 static void _thread_cleanup(Datum*);
 extern Symbol* hoc_lookup(const char*);
extern void _nrn_thread_reg(int, int, void(*)(Datum*));
void _nrn_thread_table_reg(int, nrn_thread_table_check_t);
extern void hoc_register_tolerance(int, HocStateTolerance*, Symbol***);
extern void _cvode_abstol( Symbol**, double*, int);

 extern "C" void _na_resurgent_reg() {
	int _vectorized = 1;
  _initlists();
 	ion_reg("na", -10000.);
 	_na_sym = hoc_lookup("na_ion");
 	register_mech(_mechanism, nrn_alloc,nrn_cur, nrn_jacob, nrn_state, nrn_init, hoc_nrnpointerindex, 5);
  _extcall_thread.resize(4);
  _thread_mem_init(_extcall_thread.data());
 _mechtype = nrn_get_mechtype(_mechanism[1]);
 hoc_register_parm_default(_mechtype, &_parm_default);
         hoc_register_npy_direct(_mechtype, npy_direct_func_proc);
     _nrn_setdata_reg(_mechtype, _setdata);
     _nrn_thread_reg(_mechtype, 1, _thread_mem_init);
     _nrn_thread_reg(_mechtype, 0, _thread_cleanup);
 #if NMODL_TEXT
  register_nmodl_text_and_filename(_mechtype);
#endif
   _nrn_mechanism_register_data_fields(_mechtype,
                                       _nrn_mechanism_field<double>{"gnabar"} /* 0 */,
                                       _nrn_mechanism_field<double>{"ina"} /* 1 */,
                                       _nrn_mechanism_field<double>{"g"} /* 2 */,
                                       _nrn_mechanism_field<double>{"s_inf"} /* 3 */,
                                       _nrn_mechanism_field<double>{"f_inf"} /* 4 */,
                                       _nrn_mechanism_field<double>{"tau_s"} /* 5 */,
                                       _nrn_mechanism_field<double>{"tau_f"} /* 6 */,
                                       _nrn_mechanism_field<double>{"s"} /* 7 */,
                                       _nrn_mechanism_field<double>{"f"} /* 8 */,
                                       _nrn_mechanism_field<double>{"ena"} /* 9 */,
                                       _nrn_mechanism_field<double>{"tcorr"} /* 10 */,
                                       _nrn_mechanism_field<double>{"Ds"} /* 11 */,
                                       _nrn_mechanism_field<double>{"Df"} /* 12 */,
                                       _nrn_mechanism_field<double>{"v"} /* 13 */,
                                       _nrn_mechanism_field<double>{"_g"} /* 14 */,
                                       _nrn_mechanism_field<double*>{"_ion_ena", "na_ion"} /* 0 */,
                                       _nrn_mechanism_field<double*>{"_ion_ina", "na_ion"} /* 1 */,
                                       _nrn_mechanism_field<double*>{"_ion_dinadv", "na_ion"} /* 2 */,
                                       _nrn_mechanism_field<int>{"_cvode_ieq", "cvodeieq"} /* 3 */);
  hoc_register_prop_size(_mechtype, 15, 4);
  hoc_register_dparam_semantics(_mechtype, 0, "na_ion");
  hoc_register_dparam_semantics(_mechtype, 1, "na_ion");
  hoc_register_dparam_semantics(_mechtype, 2, "na_ion");
  hoc_register_dparam_semantics(_mechtype, 3, "cvodeieq");
 	hoc_register_cvode(_mechtype, _ode_count, _ode_map, _ode_spec, _ode_matsol);
 	hoc_register_tolerance(_mechtype, _hoc_state_tol, &_atollist);
 
    hoc_register_var(hoc_scdoub, hoc_vdoub, hoc_intfunc);
 	ivoc_help("help ?1 na_resurgent /home/amaldea/code/ra-connectome/src/models/tavares_mod/na_resurgent.mod\n");
 hoc_register_limits(_mechtype, _hoc_parm_limits);
 hoc_register_units(_mechtype, _hoc_parm_units);
 }
static int _reset;
static const char *modelname = "Resurgent Na+ (ModelDB 127021 Golgi_NaR) with Zemel et al. 2021 s-edits";

static int error;
static int _ninits = 0;
static int _match_recurse=1;
static void _modl_cleanup(){ _match_recurse=1;}
static int rates(_internalthreadargsprotocomma_ double);
 
#define _deriv1_advance _thread[0].literal_value<int>()
#define _dith1 1
#define _recurse _thread[2].literal_value<int>()
#define _newtonspace1 _thread[3].literal_value<NewtonSpace*>()
 
static int _ode_spec1(_internalthreadargsproto_);
/*static int _ode_matsol1(_internalthreadargsproto_);*/
 static neuron::container::field_index _slist2[2];
  static neuron::container::field_index _slist1[2], _dlist1[2];
 static int states(_internalthreadargsproto_);
 
/*CVODE*/
 static int _ode_spec1 (_internalthreadargsproto_) {int _reset = 0; {
   rates ( _threadargscomma_ v ) ;
   Ds = ( s_inf - s ) / tau_s ;
   Df = ( f_inf - f ) / tau_f ;
   }
 return _reset;
}
 static int _ode_matsol1 (_internalthreadargsproto_) {
 rates ( _threadargscomma_ v ) ;
 Ds = Ds  / (1. - dt*( ( ( ( - 1.0 ) ) ) / tau_s )) ;
 Df = Df  / (1. - dt*( ( ( ( - 1.0 ) ) ) / tau_f )) ;
  return 0;
}
 /*END CVODE*/
 
static int states (_internalthreadargsproto_) {
  int _reset=0;
  int error = 0;
 {
  auto* _savstate1 =_thread[_dith1].get<double*>();
  auto* _dlist2 = _thread[_dith1].get<double*>() + 2;
  int _counte = -1;
 if (!_recurse) {
 _recurse = 1;
 for(int _id=0; _id < 2; _id++) {
  _savstate1[_id] = _ml->data(_iml, _slist1[_id]);
}
 error = nrn_newton_thread(_newtonspace1, 2, _slist2, neuron::scopmath::row_view{_ml, _iml}, states, _dlist2, _ml, _iml, _ppvar, _thread, _globals, _nt);
 _recurse = 0; if(error) {abort_run(error);}}
 {
   rates ( _threadargscomma_ v ) ;
   Ds = ( s_inf - s ) / tau_s ;
   Df = ( f_inf - f ) / tau_f ;
   {int _id; for(_id=0; _id < 2; _id++) {
if (_deriv1_advance) {
 _dlist2[++_counte] = _ml->data(_iml, _dlist1[_id]) - (_ml->data(_iml, _slist1[_id]) - _savstate1[_id])/dt;
 }else{
_dlist2[++_counte] = _ml->data(_iml, _slist1[_id]) - _savstate1[_id];}}}
 } }
 return _reset;}
 
static int  rates ( _internalthreadargsprotocomma_ double _lv ) {
   double _la_s , _lb_s , _la_f , _lb_f ;
 tcorr = pow( Q10 , ( ( celsius - 40.0 ) / 10.0 ) ) ;
   _la_s = tcorr * ( Shiftalpha_s + Aalpha_s * linoid ( _threadargscomma_ _lv + V0alpha_s , Kalpha_s ) ) ;
   _lb_s = tcorr * ( Shiftbeta_s + Abeta_s * linoid ( _threadargscomma_ _lv + V0beta_s , Kbeta_s ) ) ;
   s_inf = _la_s / ( _la_s + _lb_s ) ;
   tau_s = 1.0 / ( _la_s + _lb_s ) ;
   _la_f = tcorr * Aalpha_f * exp ( ( _lv - V0alpha_f ) / Kalpha_f ) ;
   _lb_f = tcorr * Abeta_f * exp ( ( _lv - V0beta_f ) / Kbeta_f ) ;
   f_inf = _la_f / ( _la_f + _lb_f ) ;
   tau_f = 1.0 / ( _la_f + _lb_f ) ;
    return 0; }
 
static void _hoc_rates(void) {
  double _r;
 Datum* _ppvar; Datum* _thread; NrnThread* _nt;
 
  if(!_prop_id) {
    hoc_execerror("No data for rates_na_resurgent. Requires prior call to setdata_na_resurgent and that the specified mechanism instance still be in existence.", NULL);
  }
  Prop* _local_prop = _extcall_prop;
  _nrn_mechanism_cache_instance _ml_real{_local_prop};
auto* const _ml = &_ml_real;
size_t const _iml{};
_ppvar = _local_prop ? _nrn_mechanism_access_dparam(_local_prop) : nullptr;
_thread = _extcall_thread.data();
double* _globals = nullptr;
if (gind != 0 && _thread != nullptr) { _globals = _thread[_gth].get<double*>(); }
_nt = nrn_threads;
 _r = 1.;
 rates ( _threadargscomma_ *getarg(1) );
 hoc_retpushx(_r);
}
 
static double _npy_rates(Prop* _prop) {
    double _r{0.0};
 Datum* _ppvar; Datum* _thread; NrnThread* _nt;
 _nrn_mechanism_cache_instance _ml_real{_prop};
auto* const _ml = &_ml_real;
size_t const _iml{};
_ppvar = _nrn_mechanism_access_dparam(_prop);
_thread = _extcall_thread.data();
double* _globals = nullptr;
if (gind != 0 && _thread != nullptr) { _globals = _thread[_gth].get<double*>(); }
_nt = nrn_threads;
 _r = 1.;
 rates ( _threadargscomma_ *getarg(1) );
 return(_r);
}
 
double linoid ( _internalthreadargsprotocomma_ double _lx , double _ly ) {
   double _llinoid;
 if ( fabs ( _lx / _ly ) < 1e-6 ) {
     _llinoid = ( _ly / 1.0 ) * ( 1.0 - _lx / _ly / 2.0 ) ;
     }
   else {
     _llinoid = ( _lx / 1.0 ) / ( exp ( _lx / _ly ) - 1.0 ) ;
     }
   
return _llinoid;
 }
 
static void _hoc_linoid(void) {
  double _r;
 Datum* _ppvar; Datum* _thread; NrnThread* _nt;
 
  Prop* _local_prop = _prop_id ? _extcall_prop : nullptr;
  _nrn_mechanism_cache_instance _ml_real{_local_prop};
auto* const _ml = &_ml_real;
size_t const _iml{};
_ppvar = _local_prop ? _nrn_mechanism_access_dparam(_local_prop) : nullptr;
_thread = _extcall_thread.data();
double* _globals = nullptr;
if (gind != 0 && _thread != nullptr) { _globals = _thread[_gth].get<double*>(); }
_nt = nrn_threads;
 _r =  linoid ( _threadargscomma_ *getarg(1) , *getarg(2) );
 hoc_retpushx(_r);
}
 
static double _npy_linoid(Prop* _prop) {
    double _r{0.0};
 Datum* _ppvar; Datum* _thread; NrnThread* _nt;
 _nrn_mechanism_cache_instance _ml_real{_prop};
auto* const _ml = &_ml_real;
size_t const _iml{};
_ppvar = _nrn_mechanism_access_dparam(_prop);
_thread = _extcall_thread.data();
double* _globals = nullptr;
if (gind != 0 && _thread != nullptr) { _globals = _thread[_gth].get<double*>(); }
_nt = nrn_threads;
 _r =  linoid ( _threadargscomma_ *getarg(1) , *getarg(2) );
 return(_r);
}
 
static int _ode_count(int _type){ return 2;}
 
static void _ode_spec(_nrn_model_sorted_token const& _sorted_token, NrnThread* _nt, Memb_list* _ml_arg, int _type) {
   Datum* _ppvar;
   size_t _iml;   _nrn_mechanism_cache_range* _ml;   Node* _nd{};
  double _v{};
  int _cntml;
  _nrn_mechanism_cache_range _lmr{_sorted_token, *_nt, *_ml_arg, _type};
  _ml = &_lmr;
  _cntml = _ml_arg->_nodecount;
  Datum *_thread{_ml_arg->_thread};
  double* _globals = nullptr;
  if (gind != 0 && _thread != nullptr) { _globals = _thread[_gth].get<double*>(); }
  for (_iml = 0; _iml < _cntml; ++_iml) {
    _ppvar = _ml_arg->_pdata[_iml];
    _nd = _ml_arg->_nodelist[_iml];
    v = NODEV(_nd);
  ena = _ion_ena;
     _ode_spec1 (_threadargs_);
  }}
 
static void _ode_map(Prop* _prop, int _ieq, neuron::container::data_handle<double>* _pv, neuron::container::data_handle<double>* _pvdot, double* _atol, int _type) { 
  Datum* _ppvar;
  _ppvar = _nrn_mechanism_access_dparam(_prop);
  _cvode_ieq = _ieq;
  for (int _i=0; _i < 2; ++_i) {
    _pv[_i] = _nrn_mechanism_get_param_handle(_prop, _slist1[_i]);
    _pvdot[_i] = _nrn_mechanism_get_param_handle(_prop, _dlist1[_i]);
    _cvode_abstol(_atollist, _atol, _i);
  }
 }
 
static void _ode_matsol_instance1(_internalthreadargsproto_) {
 _ode_matsol1 (_threadargs_);
 }
 
static void _ode_matsol(_nrn_model_sorted_token const& _sorted_token, NrnThread* _nt, Memb_list* _ml_arg, int _type) {
   Datum* _ppvar;
   size_t _iml;   _nrn_mechanism_cache_range* _ml;   Node* _nd{};
  double _v{};
  int _cntml;
  _nrn_mechanism_cache_range _lmr{_sorted_token, *_nt, *_ml_arg, _type};
  _ml = &_lmr;
  _cntml = _ml_arg->_nodecount;
  Datum *_thread{_ml_arg->_thread};
  double* _globals = nullptr;
  if (gind != 0 && _thread != nullptr) { _globals = _thread[_gth].get<double*>(); }
  for (_iml = 0; _iml < _cntml; ++_iml) {
    _ppvar = _ml_arg->_pdata[_iml];
    _nd = _ml_arg->_nodelist[_iml];
    v = NODEV(_nd);
  ena = _ion_ena;
 _ode_matsol_instance1(_threadargs_);
 }}
 
static void _thread_mem_init(Datum* _thread) {
   _thread[_dith1] = new double[4]{};
   _newtonspace1 = nrn_cons_newtonspace(2);
 }
 
static void _thread_cleanup(Datum* _thread) {
   delete[] _thread[_dith1].get<double*>();
   nrn_destroy_newtonspace(_newtonspace1);
 }

static void initmodel(_internalthreadargsproto_) {
  int _i; double _save;{
  f = f0;
  s = s0;
 {
   rates ( _threadargscomma_ v ) ;
   s = s_inf ;
   f = f_inf ;
   }
 
}
}

static void nrn_init(_nrn_model_sorted_token const& _sorted_token, NrnThread* _nt, Memb_list* _ml_arg, int _type){
_nrn_mechanism_cache_range _lmr{_sorted_token, *_nt, *_ml_arg, _type};
auto* const _vec_v = _nt->node_voltage_storage();
auto* const _ml = &_lmr;
Datum* _ppvar; Datum* _thread;
Node *_nd; double _v; int* _ni; int _iml, _cntml;
_ni = _ml_arg->_nodeindices;
_cntml = _ml_arg->_nodecount;
_thread = _ml_arg->_thread;
double* _globals = nullptr;
if (gind != 0 && _thread != nullptr) { _globals = _thread[_gth].get<double*>(); }
for (_iml = 0; _iml < _cntml; ++_iml) {
 _ppvar = _ml_arg->_pdata[_iml];
   _v = _vec_v[_ni[_iml]];
 v = _v;
  ena = _ion_ena;
 initmodel(_threadargs_);
 }
}

static double _nrn_current(_internalthreadargsprotocomma_ double _v) {
double _current=0.; v=_v;
{ {
   g = gnabar * s * f ;
   ina = g * ( v - ena ) ;
   }
 _current += ina;

} return _current;
}

static void nrn_cur(_nrn_model_sorted_token const& _sorted_token, NrnThread* _nt, Memb_list* _ml_arg, int _type) {
_nrn_mechanism_cache_range _lmr{_sorted_token, *_nt, *_ml_arg, _type};
auto const _vec_rhs = _nt->node_rhs_storage();
auto const _vec_sav_rhs = _nt->node_sav_rhs_storage();
auto const _vec_v = _nt->node_voltage_storage();
auto* const _ml = &_lmr;
Datum* _ppvar; Datum* _thread;
Node *_nd; int* _ni; double _rhs, _v; int _iml, _cntml;
_ni = _ml_arg->_nodeindices;
_cntml = _ml_arg->_nodecount;
_thread = _ml_arg->_thread;
double* _globals = nullptr;
if (gind != 0 && _thread != nullptr) { _globals = _thread[_gth].get<double*>(); }
for (_iml = 0; _iml < _cntml; ++_iml) {
 _ppvar = _ml_arg->_pdata[_iml];
   _v = _vec_v[_ni[_iml]];
  ena = _ion_ena;
 auto const _g_local = _nrn_current(_threadargscomma_ _v + .001);
 	{ double _dina;
  _dina = ina;
 _rhs = _nrn_current(_threadargscomma_ _v);
  _ion_dinadv += (_dina - ina)/.001 ;
 	}
 _g = (_g_local - _rhs)/.001;
  _ion_ina += ina ;
	 _vec_rhs[_ni[_iml]] -= _rhs;
 
}
 
}

static void nrn_jacob(_nrn_model_sorted_token const& _sorted_token, NrnThread* _nt, Memb_list* _ml_arg, int _type) {
_nrn_mechanism_cache_range _lmr{_sorted_token, *_nt, *_ml_arg, _type};
auto const _vec_d = _nt->node_d_storage();
auto const _vec_sav_d = _nt->node_sav_d_storage();
auto* const _ml = &_lmr;
Datum* _ppvar; Datum* _thread;
Node *_nd; int* _ni; int _iml, _cntml;
_ni = _ml_arg->_nodeindices;
_cntml = _ml_arg->_nodecount;
_thread = _ml_arg->_thread;
double* _globals = nullptr;
if (gind != 0 && _thread != nullptr) { _globals = _thread[_gth].get<double*>(); }
for (_iml = 0; _iml < _cntml; ++_iml) {
  _vec_d[_ni[_iml]] += _g;
 
}
 
}

static void nrn_state(_nrn_model_sorted_token const& _sorted_token, NrnThread* _nt, Memb_list* _ml_arg, int _type) {
_nrn_mechanism_cache_range _lmr{_sorted_token, *_nt, *_ml_arg, _type};
auto* const _vec_v = _nt->node_voltage_storage();
auto* const _ml = &_lmr;
Datum* _ppvar; Datum* _thread;
Node *_nd; double _v = 0.0; int* _ni;
double _dtsav = dt;
if (secondorder) { dt *= 0.5; }
_ni = _ml_arg->_nodeindices;
size_t _cntml = _ml_arg->_nodecount;
_thread = _ml_arg->_thread;
double* _globals = nullptr;
if (gind != 0 && _thread != nullptr) { _globals = _thread[_gth].get<double*>(); }
for (size_t _iml = 0; _iml < _cntml; ++_iml) {
 _ppvar = _ml_arg->_pdata[_iml];
 _nd = _ml_arg->_nodelist[_iml];
   _v = _vec_v[_ni[_iml]];
 v=_v;
{
  ena = _ion_ena;
 {  _deriv1_advance = 1;
 derivimplicit_thread(2, _slist1, _dlist1, neuron::scopmath::row_view{_ml, _iml}, states, _ml, _iml, _ppvar, _thread, _globals, _nt);
_deriv1_advance = 0;
     if (secondorder) {
    int _i;
    for (_i = 0; _i < 2; ++_i) {
      _ml->data(_iml, _slist1[_i]) += dt*_ml->data(_iml, _dlist1[_i]);
    }}
 } }}
 dt = _dtsav;
}

static void terminal(){}

static void _initlists(){
 int _i; static int _first = 1;
  if (!_first) return;
 _slist1[0] = {s_columnindex, 0};  _dlist1[0] = {Ds_columnindex, 0};
 _slist1[1] = {f_columnindex, 0};  _dlist1[1] = {Df_columnindex, 0};
 _slist2[0] = {f_columnindex, 0};
 _slist2[1] = {s_columnindex, 0};
_first = 0;
}

#if NMODL_TEXT
static void register_nmodl_text_and_filename(int mech_type) {
    const char* nmodl_filename = "/home/amaldea/code/ra-connectome/src/models/tavares_mod/na_resurgent.mod";
    const char* nmodl_file_text = 
  "TITLE Resurgent Na+ (ModelDB 127021 Golgi_NaR) with Zemel et al. 2021 s-edits\n"
  "\n"
  "COMMENT\n"
  "-----------------------------------------------------------------------------\n"
  "RESURGENT sodium channel for the Phase-1 RA PN model (step 3 of 7).\n"
  "\n"
  "PORTED FROM: ModelDB accession 127021 (Botta P, de Souza FM, Sangrey T, De\n"
  "Schutter E, Valenzuela CF, 2010, \"Alcohol excites Cerebellar Golgi Cells by\n"
  "inhibiting the Na+/K+ ATPase\", https://modeldb.science/127021), file\n"
  "Golgi_NaR.mod (original author T. Nieus; Solinas et al. 2007 Golgi-cell channel\n"
  "set, J Neurophysiol).\n"
  "\n"
  "INTEGRATION (step 3.0): in 127021 the sodium current is split into THREE\n"
  "SEPARATE mechanisms -- transient (Golgi_Na, g=gnabar*m^3*h), resurgent\n"
  "(Golgi_NaR, g=gnabar*s*f) and persistent (Golgi_NaP). This file ports ONLY the\n"
  "RESURGENT conductance (g = gnabar*s*f). It is added ON TOP of the existing\n"
  "Zemel-constrained transient na_zemel_trans, so the transient is NOT\n"
  "double-counted; Golgi_Na is deliberately NOT ported.\n"
  "\n"
  "ZEMEL et al. 2021 (doi 10.1038/s41467-021-26521-3) two s-particle edits, applied\n"
  "(hardcoded) below:\n"
  "  MEASURED/Zemel edit  Kalpha_s (exp-term denominator) : -6.81881 -> -1.0\n"
  "  MEASURED/Zemel edit  Abeta_s                          :  0.01558 -> 0.05\n"
  "Reversal: ena is READ from the section (set to Zemel's +66.5..+67 mV in Python).\n"
  "\n"
  "PORT NOTES (documented deviations from the literal 127021 file):\n"
  "  - alp_s/bet_s use a singularity-safe linoid() (as in Golgi_NaP) instead of the\n"
  "    bare x/(exp(x/K)-1); this removes the removable singularity at v+V0=0 and the\n"
  "    exp-overflow guard, and lets the TABLE be dropped so the Zemel edits / RANGE\n"
  "    params take effect directly. Mathematically identical away from the singular\n"
  "    point.\n"
  "  - Q10=3 with a 20 C reference is retained from 127021 (GAP: this temperature\n"
  "    scaling is the Golgi model's, not Zemel-derived). celsius=24 set globally.\n"
  "  - METHOD derivimplicit retained (stable for the stiff resurgent kinetics).\n"
  "-----------------------------------------------------------------------------\n"
  "ENDCOMMENT\n"
  "\n"
  "NEURON {\n"
  "    SUFFIX na_resurgent\n"
  "    USEION na READ ena WRITE ina\n"
  "    RANGE gnabar, ina, g, s_inf, f_inf, tau_s, tau_f\n"
  "}\n"
  "\n"
  "UNITS {\n"
  "    (mA) = (milliamp)\n"
  "    (mV) = (millivolt)\n"
  "}\n"
  "\n"
  "PARAMETER {\n"
  "    gnabar = 0.0017 (mho/cm2)    : TUNED magnitude (resurgent density)\n"
  "\n"
  "    : s-ALPHA\n"
  "    Aalpha_s     = -0.00493 (/ms)\n"
  "    V0alpha_s    = -4.48754 (mV)\n"
  "    Kalpha_s     = -1.0     (mV)   : ZEMEL EDIT (127021: -6.81881)\n"
  "    Shiftalpha_s = 0.00008  (/ms)\n"
  "\n"
  "    : s-BETA\n"
  "    Abeta_s      = 0.05     (/ms)   : ZEMEL EDIT (127021: 0.01558)\n"
  "    V0beta_s     = 43.97494 (mV)\n"
  "    Kbeta_s      = 0.10818  (mV)\n"
  "    Shiftbeta_s  = 0.04752  (/ms)\n"
  "\n"
  "    : f-ALPHA\n"
  "    Aalpha_f  = 0.31836   (/ms)\n"
  "    V0alpha_f = -80       (mV)\n"
  "    Kalpha_f  = -62.52621 (mV)\n"
  "\n"
  "    : f-BETA\n"
  "    Abeta_f  = 0.01014  (/ms)\n"
  "    V0beta_f = -83.3332 (mV)\n"
  "    Kbeta_f  = 16.05379 (mV)\n"
  "\n"
  "    Q10 = 3 (1)\n"
  "    celsius (degC)\n"
  "}\n"
  "\n"
  "ASSIGNED {\n"
  "    v       (mV)\n"
  "    ena     (mV)\n"
  "    ina     (mA/cm2)\n"
  "    g       (mho/cm2)\n"
  "    s_inf\n"
  "    f_inf\n"
  "    tau_s   (ms)\n"
  "    tau_f   (ms)\n"
  "    tcorr\n"
  "}\n"
  "\n"
  "STATE { s f }\n"
  "\n"
  "INITIAL {\n"
  "    rates(v)\n"
  "    s = s_inf\n"
  "    f = f_inf\n"
  "}\n"
  "\n"
  "BREAKPOINT {\n"
  "    SOLVE states METHOD derivimplicit\n"
  "    g = gnabar * s * f\n"
  "    ina = g * (v - ena)\n"
  "}\n"
  "\n"
  "DERIVATIVE states {\n"
  "    rates(v)\n"
  "    s' = (s_inf - s) / tau_s\n"
  "    f' = (f_inf - f) / tau_f\n"
  "}\n"
  "\n"
  "PROCEDURE rates(v (mV)) {\n"
  "    LOCAL a_s, b_s, a_f, b_f\n"
  "    : TAVARES RIG TEMPERATURE FIX (tavares_mod copy only; banked mod/ untouched):\n"
  "    : reference changed 20 C -> 40 C so q10 scaling = 1.0 at celsius=40 (matches\n"
  "    : the 40 C reference of the Eq-10 nat/kv31 rates). This single tcorr scales all\n"
  "    : four rates a_s/b_s/a_f/b_f (the repo port has one rates() proc, not four\n"
  "    : separate alp_s/bet_s/alp_f/bet_f FUNCTIONs -- the change covers all four).\n"
  "    tcorr = Q10 ^ ((celsius - 40 (degC)) / 10 (degC))\n"
  "\n"
  "    a_s = tcorr * (Shiftalpha_s + Aalpha_s * linoid(v + V0alpha_s, Kalpha_s))\n"
  "    b_s = tcorr * (Shiftbeta_s + Abeta_s * linoid(v + V0beta_s, Kbeta_s))\n"
  "    s_inf = a_s / (a_s + b_s)\n"
  "    tau_s = 1 / (a_s + b_s)\n"
  "\n"
  "    a_f = tcorr * Aalpha_f * exp((v - V0alpha_f) / Kalpha_f)\n"
  "    b_f = tcorr * Abeta_f * exp((v - V0beta_f) / Kbeta_f)\n"
  "    f_inf = a_f / (a_f + b_f)\n"
  "    tau_f = 1 / (a_f + b_f)\n"
  "}\n"
  "\n"
  ": Dimensionless x/(exp(x/y)-1) per mV, singularity-safe (limit -> y as x -> 0).\n"
  "FUNCTION linoid(x (mV), y (mV)) {\n"
  "    if (fabs(x / y) < 1e-6) {\n"
  "        linoid = (y / 1 (mV)) * (1 - x / y / 2)\n"
  "    } else {\n"
  "        linoid = (x / 1 (mV)) / (exp(x / y) - 1)\n"
  "    }\n"
  "}\n"
  ;
    hoc_reg_nmodl_filename(mech_type, nmodl_filename);
    hoc_reg_nmodl_text(mech_type, nmodl_file_text);
}
#endif
