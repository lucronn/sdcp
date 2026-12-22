"""The printed balance can constrain reveals only with matching visible evidence."""
from base64 import b64decode
from io import BytesIO
import unittest
import hashlib
import json
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import minefield as field
from numbered_tile_fonts import digit_font


class BalanceTests(unittest.TestCase):
    def test_portable_counter_keeps_each_original_raster_and_ratio(self):
        forms = {letter: sorted(variants) for letter, variants in field.counter_alphabet().items()}
        raw = json.dumps(forms, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "56e26e7cdc678e87025410143bbcba8068b31b80b0eb5450e9be976c7088f765")

    def test_label_shape_matches_original_grayscale_and_binary_masks(self):
        import agent
        ramp = Image.frombytes("L", (32, 8), bytes(range(256)))
        for mode in ("1", "L"):
            with self.subTest(mode=mode):
                mask = ramp.convert(mode)
                thumb = mask.resize((40, 14), Image.Resampling.BOX)
                expected = int.from_bytes(thumb.point(agent.threshold(96)).convert("1").tobytes(), "big")
                self.assertEqual(agent.label_shape(mask), expected)

    def print_count(self, text, extra=None, crop=None):
        canvas = Image.new("L", (520, 150), 224)
        draw = ImageDraw.Draw(canvas)
        font = digit_font("DejaVuSansMono.ttf", 20)
        draw.text((18, 68), text, font=font, fill=12)
        if extra:
            draw.text((270, 68), extra, font=font, fill=12)
        gray = np.asarray(canvas, dtype=np.int16)
        return field.flag_balance(gray[:, :crop], field.Grid((0,40,80), (20,60)))

    def player(self, grid, total, balance, flags=(), credits=3):
        player = field.Minefield()
        player.grid = grid
        player.flag_total = total
        player.balance = balance
        player.flags = player.confirmed_flags = frozenset(flags)
        player.button = (False, 21, 80)
        player.help = (credits, 90, 80)
        return player

    def test_original_413_pixel_footer_without_installed_fonts(self):
        # The retained Linux JPEG crop begins at the last board boundary.
        original = (
            b'iVBORw0KGgoAAAANSUhEUgAAAZ0AAAA8CAAAAACYgziBAAAX+UlEQVR42u18eZCdV3XnOXf7lrf1rs22LLUWS7LABg'
            b'tLmJDYxmZzljEJARKnAoRlhmQyQxUVYqgJmVQNTBWEDFUzBIc4ZmLwhEwlGSgGjAmxHVtgI0O8IFvGSLasXerlbd92'
            b'7z1n/uh+r1vd/dzdWO1xVDr/dL/X993v3fM7+zm38ccwRUFiUo2qELAIiSyykhDO0TokEEzQ87HITMq5vsmSzK1WRD'
            b'13IglFZSIU4EDiCzx4ieucNLkupCBGYOi5jEB7zI30i5xzqeucyMvEwAgAM1xJC6ek58W56SQW0vhztc4LwSBFz3WM'
            b'jEKrduRyNOC41zpJHhFdCEQokenFrgMNBZBEYCIQoidfNDMW2hSLnXOp68IwAORpWLroqCjQgpAX+zRrTQKtOlfrDD'
            b'IgYk/dYSEEowbpLUruDTYhAgvWCCAF9NbFpa5jASwZmVAiYm+hZekh0G5RqV7qOuvYMUg8Gx1PtnBS0qKfRs+Ba5tz'
            b'tc47Qra+J4oekKxDLqQBD7I316WWDNZKBGDP6sWuYw9aZVYxCsHe9xSLXHhSLg0XO+dS16GQCExu6sUTnXdhhUhgEn'
            b'nBcJ4RIyIzCFqh/SWxAIUrfAqLQjKyV+cbOswIDCsFDjgGhhVnWslC6BBW7hj/n0gDMwLwSp1LAb8E6DiLIhNCyPMM'
            b'HQfEiEByxXSHGV8Cy6YgYCmz8wwdKQSBBL9y/ppZqk4wslJuWyjRLqWe9XmGjtWCGZH9SvFNgrNqdIXRQUyT4UR6PN'
            b'90J1TeS6SVcg3OUL2+4roDbuzwoI3Pu5CaUTKjAL9i+/vGUaWYvE5ih9M5D08nPx1uCieFZ/SskYmEIAGEgolJiwJ0'
            b'T6aTcBJcQHDkCAjj56W5LIsoAzQ2ysiGpHNEQSSMXbZyCmIrhASiwKZlP69OZ8uZyoJCaMkFqF7cFOSE8U6CtoVWBB'
            b'5AY4qVtvKsvQ/cXKELCFlkwVJtwmLS2eF952fcOnokU4ACpBDCT/8F52SmCMyMgsMs0xE69CQDsiQ0oUcNaa9igJYo'
            b'QGB+bJwEEtHcJF879FKSgxyCAK0tOye0tdlyYyC0TsXGUa4QvIz0XO6z8oVXEqupa6oomDQ9i56SCkbhEqWDFsiYrC'
            b'v63Bkjtc0DleoF8h2lrXBL9SOLoOanX4jp95Ijx7mkABDBWxtMY+EAgHE21kwkEerl0BWWA422LWPIpAOJLMNeMpEr'
            b'B4j5yaNeiKm0+mxKIXaOBOgWMlqB44pBsgjzZaJDWglrXaglek/QnssFJmDhnJwIQyhPZpHrqetSMCALqVKrAmjELH'
            b'Vq+7GlTDuJ4mJ+OooC2YoXqTvcrZJ2y3sAAPDsiUYsFQCAS52dmNYY0zEIHe/nEL3EgiwVOuQ6FiJyp2R5MtNxkQnd'
            b'S7NJOUCdHrNSeoeS5n67UlYUWvo0inTigzCJNBcgOFtu9BC6tgSDKnWsJUo/9zlkQSonMM5tYZzumTwqJyUTswAKC0'
            b'iolCLqDFKSkIVhPlaZZ4kY2WdLdqeLoeOmf58GCQ5zzJkCQCRL1kxbNDfHsnmSQEzJscy26zBQ3dCn2xT6o0OKMggE'
            b'9SyJMyErSgWy9wLncaUZO43ORE2PpaJwyhZSgKbELBOdlo7ilraZlimDF/N0VJBIWeks9NUwU3HD9KxrARYQoGqnq9'
            b'ohl3M72PRi8GRoCucmYDhdwE8AuSUHBbgIOmoWOgwAaUllTgGgBIGSpvVFzd2KBZCwYPaeGMDsWad+fqfOAeXDzYli'
            b'ZPtIHvTsNkn0QglkEBJ5nt/x8fN9ut0SoWkkUE1s3AjDsVY1dstEJ/BUTAyrpH4xO5/zvAg3SDQ5VUpyNamDbLI/7d'
            b'lZUIhGNkUcclaisbiUtNeeOR6nuVOByfP5XEUERHyxEfVsv8Oz3oy9E0ZNeaKOtUMo5qCMLJikd+yqFxU5JpN37981'
            b'dOjAeHuyoTf2lwPXWxaFdyCAUEqP8xpHtfvf1WIF7OGaz6/5wp8UGLz7Q8MpLDsqsFHjG3/YFPLjv9LvtAn93O9z6L'
            b'Z/fI6v+8juZqxkM+am7N33YYNPfOe+pyb1W97/GmLg6uNf/ofGnptu7jtp4slwgUyOAZccFSxm2UQ3XGYABJCWjJAf'
            b'Y0RqdgNpkEIIIUWXpEBEjc4epqiQeDKD+v5Hjzocb5cuXVeOy4A9yCMWgk4jAQw5nuc804m/wVWVcm1gRG3q70vWyZ'
            b'O1K6uknIDlxmygGmvDE/CqYS95Prqf+lLymiuGN1ZU5r76b9rX99wfmZxo/O9PH0lXpfu/VrsSJ+Ij777b0sHvFtsr'
            b'Vs63TGVA4oQFLo1msfQswumfANBt8jEAHBcSSQkgnG6vT5nSOXYSEQAKDm2tSGW7nbJiVx3ITjTKa7dtqbB7gd6iD7'
            b'xiRrFgNQ8BBj60MVXCyxJs/KOD9346yAFzJRPjpE5K3lNQcJQo9mGjigUK4SfXNgRjWI+Bvejuozd//Ng3DwTeM7A3'
            b'HKaMhMZ7oED65/f1/bst5VI5II1gjz+2wWCzZp2P8lJGxs2ck4UVwYRcddM2Lf/Ptz+zfUfZ/7enL7951b4v3772vV'
            b'zIebIvHEgm5KnkkP1DX3rslL/kV98vlWThdZcxslCSRNaxgF4L51DO+JtCjd3z2COH29GWG98nOHTTfxEwp4Ow8FDB'
            b'9DbCOMybKekCylE2MVndsPmiivG8xMR33roKslOXDYNoVGSL9ZYfoJyKU02gHZsMIZrsb2YRudBWiclGKAcnpAibrU'
            b'CwyWYCW8KqGpFINJWbNQJUuSkobleLsVp8RlauWJMIVKnOVB0H61hryqq1MpOQ65lcn5R06cBvXHdy48bmtieP/uM2'
            b'+eP7B99y9aY351/5/hsHhZ8XqfOsozHwn/13BgHH/vTrt2/gtL+dy+58BXBug1LnC0epU2ZW36HRXzz6B1GOMn/y0f'
            b'/5tVWpms11tTQ7icCRF0UbDLi4ZlpJMLT5sljwfG8/+/OdLGchCE8TUBCBE6ZRlWEBoQRmAPb84Hce3B9svPa3a9Uc'
            b'9eTX7ji645b7/+bPfzmtDzzzpXsPyqt+6ZfjtDK7X09BJbToGZkFQ7T39r3itW96k6X6ybefYAxu/Zi48guDf/FJH7'
            b'n7HnD81k+uKpretB6ubS+5POrqjhcBu/LmUUyiwW3HjhzecnJs1XAtcjf8w2OPvz5siV5NuKkD8pN8w+Vr068+/pMP'
            b'/+VwWJddf2x1mKsor3f8VtOUwVrshvaVpjCvH75opPLMI/vOvP9Pt9i5gdzsOGQhLiMgI1bYZV6D17FsH+ehS1dXuA'
            b'B8wfoZdxPbeYEulPuwMJiEkxvOFFzXAOQ8I4AN/uk2GE4ef+Ku216dhsmnv1wM7v/9i/C+7Zvin37k4fBV4TOfjX+l'
            b'VnRjM6ckWW8BGJBIof/EX8mQv3XPvo+GJfu+vcX9yRtVsm7/q3a97fjR5trtiocPYayF3/dBd+u7Bl3UieGMLSSS51'
            b'Kqs+KnwYB0j9HQ6HqSozSZJH5eFssdc8NTtZe3vmd86NLaaz/xvcPf/jWQQd5B05DLhcZgxmPkOUTSzniA0u6tR8NV'
            b'wS+N3/65xx5eHc2WZgXdGBvPwodn/AMDIMhYtBMmG0tojGdrNm7tI48LmayzdYcRF1YeN86lpNmHlSOhNWXRJGBAJN'
            b'b+6uGaVupv7/7Du0bo/ruqH1hrv34varbFvT+68caRIHzUHN4QJ7PaYIiEmlmAY2H3fnnot9aHP73trte9ocG3XPP8'
            b'wca1lwUyiEc/Mvm/nrny5tWOhgfSQomm9GOnqtjqWKBUKiKpRW68efrQ4KUmm1SViU8/c8sllVaD2eJCYksdhiG/7e'
            b'DVIsi2jj7APlMKs7jjZwoVUovijgU1SihHzncqQ64yEY+UlMI8+IXbbKMdzebWrPSGYWFGMgAyCpCJV9K3BTi5YeuG'
            b'1cqDIvuCMRZPFx14gW3DzJy+lWWO4V9e4zjRiAKBGbC46pVJdaBx2QPFY68rflhcs3PDyFXvOBapIpjw4Y71pjxaji'
            b'YatY4sB84qicyAwpOgxuftu3ZtGg7gv97x6v5K4/I4HZKjQ/W+ugmDDUTl7ca1dWYg0yqDyLpq0a0ISSAurAzz5z8r'
            b'r724xpyr4muHi/cNT56iOFW9LP+0ty4uimw9mnhEmPVpv81LXV0pZV5J0epkwdz0WpIsdZ7rGiEx950KeOCHKJutwW'
            b'X5HcFTri9k3WBymARheWR0fZ8QjpB7l15n+x3g+RFHLiX06dCF7aNjobG6E+nnvtY6+OCJxnj51Hia7dXbyuvyNZuP'
            b'tqRwI/jIk5enWS1PQj1TohCCiT0hMKOyp58aWD040m7srqaHR47XUoyPR4L1iXV1HSCbErcxbDoB4Zu3Hcwn1/ZPdP'
            b'xBxeVeKaXyAu58avMNq3TueXDdHntle0JGRRHZBUKdLpcYOG5PlAdP/vHB/n9PANFk3EEnqdnIJkNB1xaVwAthG53n'
            b'llvx6VCnunXys9/2O7ZWoLffeYEiVxmN860ivLg20DeyugS5Es7KRQfgeqJnS1nf721OTBEAxF4ZYiJCIaj27U88K7'
            b'0UxeqC8YyM1jgS/SbIwuyG//v9D996+a53r05F1JXFNDCeQAoEBqHSyaL1cZlpxyIZy0agIdu1oG0iqGMBABZcVO+v'
            b'l6lVykbXsc5tqWNxElSBz0HGzS/ese29lUuwEvAp/LO9idEoJc7Lo+bGbJP97aL5qb+Xv9G3Y8jmM40Qw0h/+8fpzO'
            b'IPfHBNA023xNI041rTe+8l1rzj7UPR2cU/QgQiFjMeZu603xSThQoyt3GwWh4YrgpyQlmQwOB6z0crx0iSGYF5/kyO'
            b'EcClHTq2U66jMGw8myQUx/7Lcz/3C7XyxP9oENuBk0JCEYXeaeLoL77yrSP7fnDX53dj21C3Q5CTiDKPDoK6DwsOd6'
            b'nItgfGd5R8znFLQhqXGoEqikrBCtmRDRwVAxaYEanonJfKk2USoO3ffebyd1y80ci0Yuq+/gr9o6TGUjqaP8/GBNCZ'
            b'nsVy3WSfv7P0jl0bY+tQzSwvgiywM94dDhypSdGqdUpDUSuQhagwcHHVr1+6KeKzB3PmaE4vYfeyf/3AxX2VSBvJs2'
            b'rYP2u7KWtTZEQ3lAELhfLWWPvo85f9+uq1qw9/hoVCWzpVYePOWOU4tI3f/MWjT37u9G3b9Ux1DzOrqWlkERY+BOzD'
            b'VTdvTkOV9LUCFpS1wPncBtwo+7YI09RwzacmqjVUoV2uRXcuoJSbVtXWq/f+0ca3XLKjxK3aZldktTGabAyt1WPDi3'
            b'U22ib6p9v123dvG4w8T01TdfKdyk2XNrpRjGRMahgkHV1MBm3Opf/83kOHv/fPD99elq4HOi9o2EAEg3TZYBCi927K'
            b'RSyrDTu/elkx7fGk1u0YVI2NTFpCX6TrL93K9NxETbrazmcmj8dDBw8hyLbSZRNesbP84ZNHrpzoyp5G0ExD1BTKGi'
            b'cuuuTZYzeWUqFTEUQZqVKURLF1aiCVrCkNbRpSyM1Q13/YtyX2qek8vxkp3aZLvvuhobdefnU8aaL2losfP7hprf2e'
            b'3RSUys3FauflYuz76eadW9cI5wGha/FDylpy90xXkYhLNpnp5It2IdXp8ugm8c4v3PGeP79W9mzZ8VTPj5nn5ydSh+'
            b'FQBDbLreclDtkx81RzdYF8p2hnPFCZsYwDat8BHbg0UPH9z5K89z96n2m7K/jG/nXjdx4WbIy951/qYZY9lG1Izgx0'
            b'ZbFgzqwaxGcP6tBTK76l/Y0DWRROfvNwNlEXMinSHGVoG2D1EBwt5KAJjZSe9v3bt3+lVVZx19LaOkXB3t8Pf+uaNV'
            b'EehVZecpX8pmp/9055/VBTBIud1Xs6XuobXMs2ZzlLGOuZCOWENR2+YqnUTqthN6op50YFlSIgYd6zqfTXTVhQdxh7'
            b'pKNnc5pALtDo7K0x0+YS52lPCbSSTap2dOCVr//Gp+4b2fM63rLr/o9+69D+1bVAp303/f3e3/tcq1Fp+fZg9MBd61'
            b'4fH7hv3at1qSFn1euY9Prr7v7kdwf33Ej8hl/8+juuLT94DP7Db69pIwRU07ktG8GA23bt/U+vUDvfWM7iApuSxk/3'
            b'z+6l9jei9PYT8MV1EqR+269ZfcuDD1y5fqz9cxcPm3a4WC3ay0i3ciURUILj7q0FE8Hpr/+JnTH17/yD1ZN523RYOG'
            b'60qxuHcRoltfbp52tnqcTHEACaM+MEvRiPeZr0hwJAIBPj4pcVSBACnkFAHllgU/vcvcmeV0RdyxYOZQd+9HiwKR7Z'
            b'3frJ48H1b36i+YZNbmDzqZ+cWvfm4Ok9V8RqOD9+376Tu961bk8WdKc3DJBhHFhzev+Pn4Ct0pavwX958ifNK67bWQ'
            b'UhbOvv/I5X9ntriigvrxv78YFHkq0DIPPg4D3Zrl1hXu5w3TOizr9zAOz40RPHn6+ODiSjOw+cmRQ3veWiVf12fjZa'
            b'ZUBo86w5idHNrxmqGkT2hN2qqSXGo/d4xThVzdfDW8sqyLpRTVWOaXShzAKHXz2+c8fF0++PAQBgggBwlMXseZCFen'
            b'myfubM6ouEn1IIIRZrCqLXDgGfREC/3Yt5uiNKT+/vH61163QYHz802Qw3boLCPzveLK8aeTzfNdgo1Z85FkRffOh3'
            b'bt5s/fjJY0EWi125KXVjKMY8yiHmxtPJZLh1oOZTHHskNI01a/tKopBUPGReUSmskqah+448Oa6yy0YDzCl65hBt2K'
            b'zqQfe+kfdphR4/iVZSpCY2XZE6px9yebzu0qiF86ZJYB0B8smukJKLXbtZqpAAAoHdZnCpmVbhh1ljpo+0YU3FZF3p'
            b'9igKQzpTLO/8BLzpnXum3396WehAe3ysMqoKCQAItOglOfTaAcJTU+jgvP1Es5/age5eZiPlMKRWnGsCLKpN319XrI'
            b'tGn8n0fb87/NHdgRaqNVAPs3LbmLrqoEpRajymkcx9gIUQLNKQTTO0YS6kk8wsZGLCxKSRSDG0qpCqJaoJyCwIWtC1'
            b'WKZZLkpZrpEVYbPPstOsyCkvHSNEiVwEHUnt371/z18pL5FAsuusL0ronAbbeS0sxT7rGjZAbn74ude9dnT1/ru/ks'
            b'UfvH7LbHQUTmdTOAcVnpe/sGnLpJIteTqRSHvqxiY8r3Odg+FiFpoIGRgnCYB1qkxTh21X3Pq9ay55bF/l5ytlACpM'
            b'S1qZCuf0jBRlaAGM96g8CCDwhiA3JK0AjwSA7AxkwmkHEgqwSIWBBMBrSiV0s8bcFNAGxQwWIMoBJIEF9OARAbIFqr'
            b'0IwNS9dyoTweLMw7sUM4CH7npdAKCDri4RyhxmpUPeJHjo+F8jCw+D1+0Y7BEVLDbSGcrJwr10w+osfSpEfP3BH9wD'
            b'W6/fve7lPhvaqE5YqmKx3DkDWVz0gUsePgBxu/Laqy/dsKpnvvPClsqUShIFiZfquJJsyOqGVzUbmahdvOblfv8nPt'
            b'N/x/4Tsrzc7yks79py4pQ+HYBYsyFuhT8TOpLLo7nKXrprOGSQqRipeBFgQS/7KXmuON5yRbrsz4kwhUptU7sm2Tr0'
            b'AS9lgHQ+s5waGGJ66ZhkUVtBudcBZV4GL3fL5lmoKshl86flZEnmsuonGroMPlya38H5ylMQa3zJ7hKwVT4EV3G50x'
            b'GlL/e7czbUk+BUttx7SqFwmfce5UAxCSXRUj+bZUPnkdRLBg4FuVREqq6V4oLo5Y5OObdGkVr2HWxi9CYoEhC6ws4b'
            b'+pksG1vSgXP+JVOdiEC7XEaSGVhGL3fLViCGDsktO/jJQXG7HcXKFSTx7M8rL5RIdDrvX40sEN87J3nJxWlnvEfZ0j'
            b'myk56XbRGxZRxgYDu508sODkEubIvZdxByALfsu+WkCQCMAxBAczszSnprjz1nq9k5z1fYoXFphCCJQMD5RpYxP3LU'
            b'rejBlNTZsWNetM65ZSLwwDJOhQAvUPjzDBxvRPv0sVboVko1pzrX6bHnsrJsnes70QxCEbEoMSEIdnjeKU/67ImWUS'
            b'sldTSFzpHnfeSsOddPQSIJ5B16DooA+HxDp9Y+drwIVYErqjuHzliBns75fzGS4AklAAoOaJGZ0X+NNHn6NATFyrkd'
            b'AgDApwQ40GzPtWVDYEYBDOBRAPH5FhYgWkOJ0SsVTCIAgNIFhGA5sud4d6cEMbMHpcDCAt2rf+XEErwoqWJFbQI+DR'
            b'foZUviAgsuoHOBLqBzAZ0LdAGdC3QBnQvoXKAXQf8PbObHwAqnL5wAAAAASUVORK5CYII='
        )
        gray = np.asarray(Image.open(BytesIO(b64decode(original))), dtype=np.int16)
        grid = field.Grid((0, 39), (-39, 0))
        real = ImageFont.truetype
        def memory_font(font, *args, **kwargs):
            if isinstance(font, (str, bytes)):
                raise OSError("No installed fonts")
            return real(font, *args, **kwargs)
        field.counter_alphabet.cache_clear()
        with patch.object(ImageFont, "truetype", side_effect=memory_font):
            self.assertEqual(field.flag_balance(gray, grid), 20)
        field.counter_alphabet.cache_clear()

    def test_decimal_values_and_zero(self):
        for n in (0, 1, 7, 12, 28, 93):
            with self.subTest(value=n):
                self.assertEqual(self.print_count("Flags left: " + str(n)), n)

    def test_a_missing_or_wrong_label_cannot_supply_a_balance(self):
        for text in ("12", "Moves left: 12", "Flags lost: 12", "Flags left? 12"):
            self.assertIsNone(self.print_count(text), text)

    def test_ambiguous_incomplete_and_malformed_prints(self):
        self.assertIsNone(self.print_count("Flags left: 12", "Flags left: 7"))
        self.assertIsNone(self.print_count("Flags left: -1"))
        self.assertIsNone(self.print_count("Flags left: 012"))
        self.assertIsNone(self.print_count("Flags left: 12", crop=170))

    def test_only_a_known_balance_and_visible_normal_mode_release_a_square(self):
        grid = field.Grid((0,20,40), (0,20,40))
        board = (field.COVERED, field.COVERED, 1, 1)
        player = self.player(grid, 1, 0, [0])
        self.assertEqual(player.reconcile_counter(board, 10), ("click", {"x":30,"y":10}))
        for balance in (None, 1):
            player.balance = balance
            self.assertEqual(player.reconcile_counter(board, 20), ("skip", {}))
        player.balance = 0
        player.button = (True,21,80)
        self.assertEqual(player.reconcile_counter(board, 20), ("skip", {}))

    def test_marks_need_both_a_saturating_clue_and_enough_visible_hints(self):
        grid = field.Grid(tuple(range(0,101,20)), (0,20,40))
        player = self.player(grid, 4, 4, credits=1)
        covered = field.COVERED
        board = (3, covered, covered, covered, covered, covered, covered, 0, 0, 0)
        self.assertEqual(player.reconcile_counter(board, 10), ("click", {"x":21, "y":80}))
        self.assertEqual(player.mark_subset, {1,5,6})
        player = self.player(grid, 4, 4, credits=0)
        self.assertEqual(player.reconcile_counter(board, 10), ("skip", {}))

    def test_hint_request_when_confirmed_marks_leave_only_the_hint_budget(self):
        player = self.player(field.Grid((0,20,40), (0,20,40)), 2, 1, [1], credits=1)
        board = (1, field.COVERED, field.COVERED, field.COVERED)
        self.assertEqual(player.reconcile_counter(board, 10), ("click", {"x":90,"y":80}))
        self.assertEqual((player.spent_from, player.sent_frame), (1,10))

    def test_missing_counter_or_unconfirmed_marker_stalls_an_active_mark(self):
        player = self.player(field.Grid((0,20,40), (0,20,40)), 2, 2)
        board = (1, field.COVERED, 1, field.COVERED)
        self.assertEqual(player.reconcile_counter(board, 10), ("click", {"x":21,"y":80}))
        player.button = (True,21,80)
        player.balance = None
        self.assertEqual(player.mark(board, 12), ("skip", {}))
        player.balance = 2
        self.assertEqual(player.mark(board, 13), ("click", {"x":30,"y":10}))
        self.assertEqual(player.mark(board, 14), ("skip", {}))
