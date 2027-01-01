from typing import Dict
from optibar.gui.view.body.calculation.notebook import SettingsPane
from optibar.gui.view.utils.messages import showerror
from optibar.gui.control.utils.job import EngineJob
from .special_lengths import Rebar
from optibar.core.codes import DEFAULT_CODE, get_code

STALE_CHECK_INTERVAL = 600 # ms


class Calc():
    def __init__(self, calc_note: SettingsPane, project_data: Dict, result_data: Dict) -> None:
        self.calc_type = calc_note.calc_type
        self.setting = calc_note.setting
        self.request_frame = calc_note.request
        self.special_lengths = calc_note.setting.advanced.special_length
        self.code_frame = calc_note.setting.basic.code
        self.code = self.code_frame.get_value() # the code the special lengths are of
        self.units = self.code_frame.get_units()
        self.job = None

        # bind to events
        self.request_frame.bind('<<calc-pressed>>', self.calc_pressed)
        self.calc_type.bind('<<calc-type-changed>>', self.calc_type_changed)
        self.special_lengths.bind('<<check-changed>>', self.check_changed)
        self.special_lengths.bind('<<reset-pressed>>', self.reset_pressed)
        self.code_frame.bind('<<code-changed>>', self.code_changed)
        self.code_frame.bind('<<units-changed>>', self.units_changed)

        # variables
        self.result_data = result_data
        self.project_data = project_data
        project_data['is_available'].trace_add('write', self.project_data_changed)

        # initialize
        self.request_frame.set_status("Waiting for input file ...")
        project_data['is_available'].set(False)
        self._stale_after = None
        self.request_frame.bind('<Destroy>', self._cancel_stale_check, add='+')
        self._check_stale()

    def _cancel_stale_check(self, event=None):
        if self._stale_after is not None:
            self.request_frame.after_cancel(self._stale_after)
            self._stale_after = None

    def _current_request(self):
        """the calc type and settings as they are now, or None while an entry is being edited"""
        try:
            return (self.calc_type.get_value(), self._config())
        except Exception:
            return None

    def _config(self) -> Dict:
        """the settings for the engine. Special lengths that are still the values of the code are left
        out, so the engine applies the code itself, with the rules that depend on the strip (a longer
        Ld for closely spaced bars); only lengths the user changed replace those of the code."""
        config = self.setting.get_values()
        config['type_number'].update(self.calc_type.get_type_number())
        if self.project_data['is_available'].get():
            materials = self.project_data['data']['materials']
            try:
                code_values = Rebar.get_values(fc=materials['fc'], fy=materials['fy'], code=self.code, units=self.units)
            except ValueError:
                return config
            special = config['special_lengths']
            section = self.units.section
            as_shown = {item: {subitem: [section.si(round(section.of(code_values[item][subitem][d]))) for d in special['diameters']]
                               for subitem in code_values[item]} for item in code_values}
            if all(special[item] == as_shown[item] for item in as_shown):
                del config['special_lengths']
        return config

    def _check_stale(self):
        """marks the results out of date when the settings changed after the calculation"""
        data = self.result_data['data']
        if self.result_data['is_available'].get() and data is not None:
            current = self._current_request()
            if current is not None:
                stale = current != (data['calc_type'], data['config'])
                if self.result_data['stale'].get() != stale:
                    self.result_data['stale'].set(stale)
        self._stale_after = self.request_frame.after(STALE_CHECK_INTERVAL, self._check_stale)

    def check_changed(self, *args):
        if self.special_lengths.get_checked():
            self.special_lengths.set_columns_state('disabled')
            if self.project_data['is_available'].get():
                values = Rebar.calc_automatic(self.special_lengths.get_values()['ld']['bottom'], self.code, self.units)
                self.special_lengths.set_values(values)
        else:
            self.special_lengths.set_columns_state('!disabled')

    def reset_pressed(self, *args):
        if self.project_data['is_available'].get():
            materials = self.project_data['data']['materials']
            try:
                values = Rebar.get_values(fc=materials['fc'], fy=materials['fy'], code=self.code, units=self.units)
            except ValueError as e: # e.g. a concrete grade the code doesn't allow
                showerror('Design code', f'{get_code(self.code).title} can not be used for this model:\n\n{e}')
                return False
            self.special_lengths.set_material(fc=materials['fc'], fy=materials['fy'], code=self.code)
            self.special_lengths.set_values(values)
        return True

    def _apply_code(self, code: str) -> None:
        self.code = code
        self.code_frame.set_value(code)
        self._set_bar_sizes()

    def _set_bar_sizes(self) -> None:
        """offers the bar sizes of the units, or else of the code"""
        bar_sizes = self.units.bar_sizes or get_code(self.code).bar_sizes
        self.setting.basic.set_bar_sizes(bar_sizes, self.units)
        self.special_lengths.set_bar_sizes(bar_sizes, self.units)
        self.setting.advanced.typical.table.set_bar_sizes(bar_sizes, self.units)

    def units_changed(self, *args):
        """other units: the settings are converted, and the special lengths are those of the code again"""
        units = self.code_frame.get_units()
        if units is self.units:
            return
        self.units = units
        self.setting.basic.set_units(units)
        self._set_bar_sizes()
        self.reset_pressed()

    def code_changed(self, *args):
        """another design code: its bar sizes and its special lengths"""
        previous, code = self.code, self.code_frame.get_value()
        if code == previous:
            return
        self._apply_code(code)
        if not self.reset_pressed():
            self._apply_code(previous)
            self.reset_pressed()

    def project_data_changed(self,*args):
        self._stop_job()

        # refesh results
        self.result_data['is_available'].set(False)
        self.result_data['data'] = None

        # adopt calc note
        self.request_frame.set_button_label('Calculate')
        if self.project_data['is_available'].get() == False:
            self.request_frame.set_status("Waiting for input file ...")
            self.request_frame.set_button_state('disabled')
            self.setting.advanced.typical.set_strip_names([])
        else:
            self.request_frame.set_status("Ready")
            self.request_frame.set_button_state('!disabled')
            self.setting.advanced.typical.set_strip_names(self.project_data['data']['strip_names'])
            if not self.reset_pressed() and self.code != DEFAULT_CODE:
                # the model doesn't suit the chosen code, its lengths would be stale
                self._apply_code(DEFAULT_CODE)
                self.reset_pressed()

    def calc_type_changed(self, *args):
        self.calc_type.show_fields()

    def _stop_job(self):
        if self.job is not None:
            self.job.stop()
            self.job = None
        self.request_frame.stop_progress()

    def calc_pressed(self, *args):
        if self.job is not None:
            self._stop_job()
            self.request_frame.set_status("Stopped")
            self.request_frame.set_button_label('Calculate')
            return

        calc_type = self.calc_type.get_value()
        config = self._config()
        self.result_data['is_available'].set(False)
        self.result_data['data'] = None

        def on_progress(done: int, total: int):
            self.request_frame.set_progress(done, total)
            self.request_frame.set_status(f'Running, {done} of {total} combinations done')

        def on_done(result):
            self.job = None
            self.request_frame.stop_progress()
            self.request_frame.set_button_label('Calculate')
            self.request_frame.set_status('Finished')
            self.result_data['data'] = {
                'calc_type': calc_type,
                'config': config,
                'input_file': self.project_data['data']['file_path'],
                'result_data': result,
            }
            self.result_data['stale'].set(False)
            self.result_data['is_available'].set(True)

        def on_error(message: str):
            self.job = None
            self.request_frame.stop_progress()
            self.request_frame.set_button_label('Calculate')
            self.request_frame.set_status('Failed')
            showerror('Calculation error', 'The calculation failed.\n\n' + message.strip().splitlines()[-1])
            print(message)

        self.request_frame.set_button_label('Stop')
        self.request_frame.set_status('Running')
        self.request_frame.start_progress()
        self.job = EngineJob(
            self.request_frame,
            calc_type,
            self.project_data['data']['input_data'],
            config,
            on_progress=on_progress,
            on_done=on_done,
            on_error=on_error,
        )
