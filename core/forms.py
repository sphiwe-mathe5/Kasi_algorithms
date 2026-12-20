from django import forms
from .models import Post
from submit.models import Profile


class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['title', 'content', 'image', 'url' ]
        widgets = {
            'image': forms.ClearableFileInput(attrs={'accept': 'image/*'}),
        }
    

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        self.fields['image'].required = True


    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image:
            if image.size > 5 * 1024 * 1024: 
                raise forms.ValidationError("Image file too large ( > 5MB )")
        return image


class ContactForm(forms.Form):
    name = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'placeholder': 'Your name', 'autocomplete': 'name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'placeholder': 'you@example.com', 'autocomplete': 'email'}))
    subject = forms.CharField(max_length=150, required=False, widget=forms.TextInput(attrs={'placeholder': 'What is it about?'}))
    message = forms.CharField(min_length=10, max_length=5000, widget=forms.Textarea(attrs={'rows': 6, 'placeholder': 'Tell me about your project or idea...'}))
    # Honeypot: hidden from people, bots tend to fill it in.
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={'tabindex': '-1', 'autocomplete': 'off'}))
